#!/usr/bin/env python3
import time
from dataclasses import dataclass
from typing import List
from std_msgs.msg import String

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy

import DR_init

# =============================
# 로봇 기본 설정
# =============================
ROBOT_ID = "dsr01"
ROBOT_MODEL = "m0609"

DR_init.__dsr__id = ROBOT_ID
DR_init.__dsr__model = ROBOT_MODEL


# =============================
# 레시피 모델 (DB용 PourStep과 동일 개념)
# =============================
@dataclass
class PourStep:
    water: int           # 물 양 (ml 기준 가정)
    speed: str           # 기울이는 속도: "slow" / "medium" / "fast"
    circle_size: str      # 써클 크기: "small" / "medium" / "large"
    circle_speed: str     # 써클 속도: "slow" / "medium" / "fast"


# =============================
# 매핑용 테이블
# =============================

# 써클링 반경(mm) 매핑
CIRCLE_SIZE_TO_RADIUS_MM = {
    "small": 8.0,
    "medium": 12.0,
    "large": 16.0,
}
DEFAULT_CIRCLE_RADIUS_MM = 10.0

# 써클링 속도 모드 (pour_over에서 그대로 사용)
CIRCLE_SPEED_MODE_MAP = {
    "slow": "slow",
    "medium": "medium",
    "fast": "fast",
}
DEFAULT_CIRCLE_SPEED_MODE = "medium"

# 속도별 기울기/시간 프로파일
# - delta_deg: 이 단계에서 추가로 기울일 각도
# - time_per_10ml: 10ml당 소요 시간(sec)
BASE_TILT_START_DEG = 15.0
MAX_TILT_END_DEG    = 35.0
SPEED_PROFILE = {
    "slow": {
        "delta_deg": 5.0,
        "time_per_10ml": 2.8,
    },
    "medium": {
        "delta_deg": 7.0,
        "time_per_10ml": 2.0,
    },
    "fast": {
        "delta_deg": 9.0,
        "time_per_10ml": 1.5,
    },
}
DEFAULT_SPEED_KEY = "medium"

MIN_TILT_TIME_SEC = 4.0  # 너무 짧은 시간 방지용 최소값

# Tilt시 보정
X_COMP_PER_DEG = 1.5
X_COMP_SIGN    = 1.0
Z_COMP_PER_DEG = 3.0
Z_COMP_SIGN    = 1.0


class RecipeManager:
    """
    1, 2, 3차 추출 레시피(PourStep 리스트)를 받아서
    실제 로봇 모션(pour_over, hold_horizontally 등)을 실행하는 매니저.
    """
    def __init__(self, node: Node):
        self.node = node
        self.logger = node.get_logger()

        # 상태 퍼블리셔
        qos = QoSProfile(
            depth=10,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
        )
        self.status_pub = node.create_publisher(String, "brew_status", qos)
        self.current_step_index = 0

        from baro_utils.go_home import move_to_home
        from baro_utils.gripper_node import (
            setup_gripper,
            is_gripper_closed,
            open_gripper,
            close_gripper,
        )
        from motion_controller.pouring_node import pour_over, hold_horizontally
        from motion_controller.posing_node import (
            grounds_grip_position,
            grounds_pour_position,
            port_grip_position,
            dripping_position,
            dripper_grip_position,
        )

        self.lin_vel = [50.0, 100.0]
        self.lin_acc = [50.0, 50.0]

        self.move_to_home = move_to_home
        self.setup_gripper = setup_gripper
        self.is_gripper_closed = is_gripper_closed
        self.open_gripper = open_gripper
        self.close_gripper = close_gripper
        self.pour_over = pour_over
        self.hold_horizontally = hold_horizontally
        self.grounds_grip_position = grounds_grip_position
        self.grounds_pour_position = grounds_pour_position
        self.port_grip_position = port_grip_position
        self.dripping_position = dripping_position
        self.dripper_grip_position = dripper_grip_position

    def publish_status(self, phase: str, step_idx: int | None = None):
        """
        phase 예시:
          - "ready"
          - "blooming"
          - "extract_1", "extract_2", "extract_3"
          - "done"
        step_idx는 필요하면 단계 번호(1,2,3) 같이 넣는 용도
        """
        msg = String()
        if step_idx is None:
            msg.data = phase
        else:
            msg.data = f"{phase}:{step_idx}"

        self.status_pub.publish(msg)
        self.logger.info(f"[STATUS] {msg.data}")


    # -------------------------
    # 매핑 로직
    # -------------------------

    def step_to_motion_params(
        self,
        step: PourStep,
        prev_tilt_end_deg: float,
    ):
        """
        PourStep -> pour_over 인자(circle_radius, circle_speed_mode,
        tilt_start_deg, tilt_end_deg, tilt_time)로 변환.
        """

        # 써클 반경
        circle_radius = CIRCLE_SIZE_TO_RADIUS_MM.get(
            step.circle_size,
            DEFAULT_CIRCLE_RADIUS_MM,
        )

        # 써클 속도
        circle_speed_mode = CIRCLE_SPEED_MODE_MAP.get(
            step.circle_speed,
            DEFAULT_CIRCLE_SPEED_MODE,
        )

        # 기울기/시간 프로파일
        profile = SPEED_PROFILE.get(step.speed, SPEED_PROFILE[DEFAULT_SPEED_KEY])

        # 시작 각도:
        #   - 첫 단계: 20도에서 시작 (기본값)
        #   - 이후 단계: 이전 단계의 끝 각도에서 다시 시작
        if prev_tilt_end_deg <= 0.0:
            tilt_start_deg = BASE_TILT_START_DEG
        else:
            tilt_start_deg = prev_tilt_end_deg

        # 이번 단계에서 추가로 기울일 각도
        tilt_delta_deg = profile["delta_deg"]
        tilt_end_deg = tilt_start_deg + tilt_delta_deg

        # 물 양에 비례해서 시간을 늘림 (선형 가정)
        #  water: ml 기준, 10ml 당 time_per_10ml 초
        time_per_10ml = profile["time_per_10ml"]
        tilt_time = (step.water / 10.0) * time_per_10ml
        tilt_time = max(tilt_time, MIN_TILT_TIME_SEC)

        self.logger.info(
            f"[MAPPING] step: {step} -> "
            f"circle_radius={circle_radius:.1f}mm, "
            f"circle_speed_mode={circle_speed_mode}, "
            f"tilt_start_deg={tilt_start_deg:.1f}, "
            f"tilt_end_deg={tilt_end_deg:.1f}, "
            f"tilt_time={tilt_time:.1f}s",
        )

        return circle_radius, circle_speed_mode, tilt_start_deg, tilt_end_deg, tilt_time

    def blooming(self):
        from motion_controller.posing_node import shift_x_relative

        self.logger.info("[STEP] Blooming: 40ml, medium")
        self.publish_status("blooming", step_idx=0)

        blooming_step = PourStep(
            water=40,
            speed="medium",
            circle_size="medium",
            circle_speed="medium",
        )

        (
            bloom_circle_radius,
            bloom_circle_speed_mode,
            bloom_tilt_start_deg,
            bloom_tilt_end_deg,
            bloom_tilt_time,
        ) = self.step_to_motion_params(blooming_step, prev_tilt_end_deg=0.0)

        bloom_tilt_delta = bloom_tilt_end_deg - bloom_tilt_start_deg
        bloom_dx = X_COMP_SIGN * X_COMP_PER_DEG * bloom_tilt_delta
        bloom_dz = Z_COMP_SIGN * Z_COMP_PER_DEG * bloom_tilt_delta

        self.logger.info(
            f"[BLOOMING] tilt {bloom_tilt_start_deg:.1f}→{bloom_tilt_end_deg:.1f} "
            f"(Δ={bloom_tilt_delta:.1f}) -> X 보정 dx={bloom_dx:.1f}mm"
            f"(Δ={bloom_tilt_delta:.1f}) -> Z 보정 dx={bloom_dz:.1f}mm"
        )

        shift_x_relative(bloom_dx, bloom_dz)

        self.pour_over(
            node=self.node,
            circle_radius=bloom_circle_radius,
            circle_speed_mode=bloom_circle_speed_mode,
            tilt_start_deg=bloom_tilt_start_deg,
            tilt_end_deg=bloom_tilt_end_deg,
            tilt_time=bloom_tilt_time,
        )

        self.hold_horizontally(self.node, bloom_tilt_end_deg)
        self.logger.info(f"[BLOOMING] hold at {bloom_tilt_end_deg:.1f} deg")

        time.sleep(10.0)

        shift_x_relative(-bloom_dx, -bloom_dz)

        return bloom_tilt_end_deg

    # -------------------------
    # 실제 레시피 실행 로직
    # -------------------------

    def run_recipe(self, steps: List[PourStep]):
        from motion_controller.posing_node import shift_x_relative

        time.sleep(1.0)

        if not steps:
            self.logger.error("레시피 스텝이 비어 있습니다. 중단합니다.")
            return

        if len(steps) != 3:
            self.logger.warn(
                f"레시피 스텝 개수가 3이 아닙니다 (len={len(steps)}). "
                "현재 구현은 3차 추출을 기준으로 동작합니다."
            )

        self.publish_status("ready")

        # 0. 초기 셋업 -> 드리퍼 올리기
        self.logger.info("=== RecipeManager: 초기 셋업 시작 ===")
        self.setup_gripper(self.node)
        if self.is_gripper_closed():
            self.open_gripper()
        self.publish_status("preparing")
        self.move_to_home(self.node)
        self.dripper_grip_position(self.node, returning=True)

        # 1. 커피가루 컨테이너 픽업 -> 쏟기 -> 반납
        self.logger.info("[STEP] Grounds: pickup -> pour -> return")
        self.grounds_grip_position(self.node, returning=False)
        self.grounds_pour_position(self.node)
        self.grounds_grip_position(self.node, returning=True)

        # 2. 드립포트 픽업 -> 드리핑 위치로 이동
        self.logger.info("[STEP] Drip pot: pickup -> move to dripping position")
        self.port_grip_position(self.node, returning=False)
        self.dripping_position(self.node)

        # 3. 블루밍 단계
        prev_tilt_end_deg = self.blooming()

        # 4. 레시피 스텝 순차 실행 (1차, 2차, 3차)
        self.logger.info("=== Recipe pouring START ===")

        for idx, step in enumerate(steps, start=1):
            self.logger.info(f"[EXTRACT {idx}] Start")
            self.publish_status(f"extract_{idx}", step_idx=idx)

            (
                circle_radius,
                circle_speed_mode,
                tilt_start_deg,
                tilt_end_deg,
                tilt_time,
            ) = self.step_to_motion_params(step, prev_tilt_end_deg)

            tilt_delta = tilt_end_deg - tilt_start_deg

            dx = X_COMP_SIGN * X_COMP_PER_DEG * tilt_delta
            dz = Z_COMP_SIGN * Z_COMP_PER_DEG * tilt_delta

            self.logger.info(
                f"[EXTRACT {idx}] tilt {tilt_start_deg:.1f}→{tilt_end_deg:.1f} (Δ={tilt_delta:.1f})"
                f" -> X 보정 dx={dx:.1f}mm"
            )

            shift_x_relative(dx, dz)

            # 실제 드립 모션
            self.pour_over(
                node=self.node,
                circle_radius=circle_radius,
                circle_speed_mode=circle_speed_mode,
                tilt_start_deg=tilt_start_deg,
                tilt_end_deg=tilt_end_deg,
                tilt_time=tilt_time,
            )

            # 해당 각도에서 잠시 유지 (물 떨어지도록)
            self.hold_horizontally(self.node, tilt_end_deg)
            self.logger.info(f"[EXTRACT {idx}] hold at {tilt_end_deg:.1f} deg")
            time.sleep(10.0)  # 추출 사이 대기 (초) – 필요시 조정

            shift_x_relative(-dx, -dz)

            prev_tilt_end_deg = tilt_end_deg

            self.logger.info(f"[COMP] tilt_delta={tilt_delta:.1f}deg -> dx={dx:.1f}mm 보정")

        self.logger.info("=== Recipe pouring DONE ===")

        # 5. 포트 반납 & 홈 복귀
        self.logger.info("[STEP] Drip pot: return & move home")
        self.port_grip_position(self.node, returning=True)

        # 6. 드리퍼 내려놓기
        self.dripper_grip_position(self.node, returning=False)

        self.move_to_home(self.node)

        self.logger.info("=== RecipeManager: 전체 레시피 수행 완료 ===")
        self.publish_status("done")
        time.sleep(2.0)
        self.publish_status("ready")


# =============================
# ROS 파라미터에서 3단계 레시피 읽어오기
# =============================

def declare_recipe_parameters(node: Node):
    """
    step1/2/3에 대해 파라미터 선언.
    ex)
      step1.water        (int, ml 단위)
      step1.speed        ("slow"/"medium"/"fast")
      step1.circle_size  ("small"/"medium"/"large")
      step1.circle_speed ("slow"/"medium"/"fast")
    """

    # 기본값은 그냥 예시 레시피로 설정
    defaults = {
        1: {"water": 80, "speed": "slow", "circle_size": "medium", "circle_speed": "slow"},
        2: {"water": 80, "speed": "medium", "circle_size": "medium", "circle_speed": "medium"},
        3: {"water": 80, "speed": "fast",   "circle_size": "large",  "circle_speed": "fast"},
    }

    for i in range(1, 4):
        d = defaults[i]
        node.declare_parameter(f"step{i}.water", d["water"])
        node.declare_parameter(f"step{i}.speed", d["speed"])
        node.declare_parameter(f"step{i}.circle_size", d["circle_size"])
        node.declare_parameter(f"step{i}.circle_speed", d["circle_speed"])


def load_steps_from_parameters(node: Node) -> List[PourStep]:
    steps: List[PourStep] = []
    logger = node.get_logger()

    for i in range(1, 4):
        water_param = node.get_parameter(f"step{i}.water")
        speed_param = node.get_parameter(f"step{i}.speed")
        circle_size_param = node.get_parameter(f"step{i}.circle_size")
        circle_speed_param = node.get_parameter(f"step{i}.circle_speed")

        water = int(water_param.value)
        speed = str(speed_param.value) if speed_param.value else "medium"
        circle_size = str(circle_size_param.value) if circle_size_param.value else "medium"
        circle_speed = str(circle_speed_param.value) if circle_speed_param.value else "medium"

        step = PourStep(
            water=water,
            speed=speed,
            circle_size=circle_size,
            circle_speed=circle_speed,
        )
        logger.info(f"[PARAM] step{i} loaded: {step}")
        steps.append(step)

    return steps


# =============================
# main
# =============================

def main(args=None):
    rclpy.init(args=args)
    node = rclpy.create_node("recipe_manager", namespace=ROBOT_ID)
    DR_init.__dsr__node = node
    logger = node.get_logger()

    # 레시피 파라미터 선언 & 로드
    declare_recipe_parameters(node)
    steps = load_steps_from_parameters(node)

    manager = RecipeManager(node)

    try:
        logger.info("=== RecipeManager 노드 시작 ===")
        manager.run_recipe(steps)
        logger.info("=== RecipeManager 노드 종료 ===")
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
    finally:
        rclpy.shutdown()


if __name__ == "__main__":
    main()
