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
    water: int            # 물 양 (ml 기준 가정)
    speed: str            # 기울이는 속도: "slow" / "medium" / "fast"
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
        "delta_deg": 9.0,
        "time_per_10ml": 2.8,
    },
    "medium": {
        "delta_deg": 10.0,
        "time_per_10ml": 2.0,
    },
    "fast": {
        "delta_deg": 13.0,
        "time_per_10ml": 1.5,
    },
}
DEFAULT_SPEED_KEY = "medium"

MIN_TILT_TIME_SEC = 4.0  # 너무 짧은 시간 방지용 최소값

# Tilt시 보정
X_COMP_PER_DEG = 1.0
X_COMP_SIGN    = 1.0
Z_COMP_PER_DEG = 3.0
Z_COMP_SIGN    = 1.0

# =============================
# 최초 플로우(물 나오기 시작) 각도 감지용 상수
# =============================
FLOW_DETECT_DELTA_G = 3.0        # 기준 무게보다 이만큼 증가하면 "물이 나오기 시작"했다고 판단
FLOW_DETECT_STEP_DEG = 0.5       # 한 번에 기울이는 각도 (deg)
FLOW_DETECT_MAX_DEG = 40.0       # 이 각도까지 기울였는데도 변화 없으면 실패로 간주
FLOW_DETECT_WAIT_SEC = 0.05       # 각 스텝 후 무게 안정화 대기 시간 (sec)
FLOW_DETECT_VEL = 7.0            # 최초 플로우 감지용 기울임 속도 (deg/s)
FLOW_DETECT_ACC = 20.0           # 최초 플로우 감지용 가속도 (deg/s^2)

FLOW_SPIKE_THRESHOLD_G = 150.0    # 한 번에 이 값 이상 튀면 스파이크로 보고 무시
FLOW_DETECT_MIN_CONSEC = 2       # 역치(Δ≥FLOW_DETECT_DELTA_G) 이상이 최소 몇 번 연속이어야 플로우로 인정할지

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

    def detect_initial_flow_angle(self) -> float:
        """
        수평 상태에서 아주 천천히 J6를 기울여가며
        로드셀 무게가 일정 이상 증가하는 순간의 각도를 '최초 플로우 각도'로 반환한다.

        - 써클링 없음
        - 실패 시 BASE_TILT_START_DEG로 fallback
        - 이 함수가 끝날 때 로봇은 이미 해당 각도만큼 기울어진 상태가 된다.
        """
        import motion_controller.pouring_node as pouring
        from DSR_ROBOT2 import (
            amovej,
            DR_MV_MOD_REL,
            DR_MV_RA_DUPLICATE,
        )
        import rclpy

        logger = self.logger

        # 0) 로드셀 구독 보장
        pouring.ensure_weight_subscription(self.node)

        # ----------------------------------------
        # 1) baseline 안정화 구간 (이 부분을 단순 + 안정적으로 다시 작성)
        #
        #   - TOTAL_TIMEOUT 동안 계속 spin_once를 돌리며 새 weight를 받고
        #   - "마지막으로 크게 변한 시점"으로부터 STABLE_WINDOW 동안
        #     변화가 거의 없으면 그때 값을 baseline으로 사용
        # ----------------------------------------
        BASELINE_TOTAL_TIMEOUT = 5.0      # 전체 최대 대기 시간
        STABLE_WINDOW_SEC      = 1.0      # 최근 STABLE_WINDOW 동안 변화 거의 없으면 OK
        BASELINE_EPSILON_G     = 0.5      # ±0.5g 이내면 "변화 거의 없음"으로 간주

        start_t = time.time()
        last_change_t = start_t

        # 첫 값 (드리퍼/컵이 올라가기 전일 수도 있고, 후일 수도 있음)
        # 어차피 변화가 크게 생기면 last_change_t가 갱신됨.
        rclpy.spin_once(self.node, timeout_sec=0.1)
        last_w = pouring.LATEST_WEIGHT
        samples = [last_w]

        logger.info(
            "[FLOW_DETECT] baseline stabilization start | "
            f"total_timeout={BASELINE_TOTAL_TIMEOUT}s, "
            f"stable_window={STABLE_WINDOW_SEC}s, eps={BASELINE_EPSILON_G}g"
        )

        while time.time() - start_t < BASELINE_TOTAL_TIMEOUT:
            # 새 메시지 기다리기
            rclpy.spin_once(self.node, timeout_sec=0.2)
            w = pouring.LATEST_WEIGHT
            diff = abs(w - last_w)

            if diff > BASELINE_EPSILON_G:
                # 무게가 의미 있게 바뀌었다 → 새로운 상태라고 보고
                # 여기부터 다시 "안정"을 기다린다.
                last_change_t = time.time()
                samples = [w]
            else:
                # 거의 안 바뀌면 안정 구간 후보로 누적
                samples.append(w)

            last_w = w

            # 최근 last_change_t 이후로 STABLE_WINDOW 이상 지났으면
            # "이 상태에서 충분히 안정되었다"라고 보고 종료
            if time.time() - last_change_t >= STABLE_WINDOW_SEC and len(samples) >= 1:
                break

        # baseline = 최근 안정 구간의 평균
        if samples:
            baseline = sum(samples) / len(samples)
        else:
            baseline = last_w

        prev_valid = baseline
        over_count = 0  # Δ ≥ FLOW_DETECT_DELTA_G 상태가 연속으로 몇 번 나왔는지

        logger.info(
            f"[FLOW_DETECT] baseline fixed at {baseline:.2f}g "
            f"(samples={len(samples)})"
        )

        # ----------------------------------------
        # 2) 실제 플로우 각도 탐색
        # ----------------------------------------
        logger.info(
            f"[FLOW_DETECT] start tilt search | baseline_weight={baseline:.2f}g, "
            f"step_deg={FLOW_DETECT_STEP_DEG}, max_deg={FLOW_DETECT_MAX_DEG}, "
            f"spike_thr={FLOW_SPIKE_THRESHOLD_G}g, min_consec={FLOW_DETECT_MIN_CONSEC}"
        )

        moved_deg = 0.0

        while moved_deg < FLOW_DETECT_MAX_DEG:
            # 2-1) J6를 살살 기울이기 (상대)
            step = FLOW_DETECT_STEP_DEG
            TILT_STEP = [0.0, 0.0, 0.0, 0.0, 0.0, step]

            with pouring.ROBOT_API_LOCK:
                amovej(
                    TILT_STEP,
                    vel=FLOW_DETECT_VEL,
                    acc=FLOW_DETECT_ACC,
                    mod=DR_MV_MOD_REL,
                    ra=DR_MV_RA_DUPLICATE,
                )

            moved_deg += step

            # 2-2) 약간 기다리면서 무게 확인 (기다리는 동안에도 콜백 계속 돌려줌)
            t_wait_start = time.time()
            while time.time() - t_wait_start < FLOW_DETECT_WAIT_SEC:
                rclpy.spin_once(self.node, timeout_sec=0.0)
                time.sleep(0.01)

            raw = pouring.LATEST_WEIGHT

            # (선택) 너무 큰 점프는 "상태 전환"으로 보고 baseline 리셋
            diff = raw - prev_valid
            if abs(diff) > FLOW_SPIKE_THRESHOLD_G:
                logger.warn(
                    f"[FLOW_DETECT] large jump detected -> baseline reset: "
                    f"raw={raw:.2f}g, prev_valid={prev_valid:.2f}g, "
                    f"diff={diff:.2f}g > {FLOW_SPIKE_THRESHOLD_G}g"
                )
                baseline = raw
                prev_valid = raw
                over_count = 0
                logger.info(
                    f"[FLOW_DETECT] angle={moved_deg:.2f}deg, "
                    f"new_baseline={baseline:.2f}g (flow detection restarted)"
                )
                continue

            current = raw
            prev_valid = current
            delta = current - baseline

            logger.info(
                f"[FLOW_DETECT] angle={moved_deg:.2f}deg, "
                f"weight={current:.2f}g, delta={delta:.2f}g, "
                f"over_count={over_count}"
            )

            # 3) baseline 대비 증가량이 충분한지 체크 (증가 방향만 봄)
            if delta >= FLOW_DETECT_DELTA_G:
                over_count += 1
                logger.info(
                    f"[FLOW_DETECT] delta over threshold: "
                    f"delta={delta:.2f}g >= {FLOW_DETECT_DELTA_G}g "
                    f"({over_count}/{FLOW_DETECT_MIN_CONSEC})"
                )
            else:
                if over_count > 0:
                    logger.info(
                        f"[FLOW_DETECT] delta back below threshold, "
                        f"reset over_count (delta={delta:.2f}g)"
                    )
                over_count = 0

            # 4) N번 연속 기준 초과되면 "진짜 플로우 시작"으로 인정
            if over_count >= FLOW_DETECT_MIN_CONSEC:
                logger.info(
                    f"[FLOW_DETECT] FLOW CONFIRMED at {moved_deg:.2f}deg "
                    f"(delta={delta:.2f}g, over_count={over_count})"
                )
                return moved_deg

        # 여기까지 왔다는 건 max_deg까지 기울여도 유의미한 증가가
        # 연속적으로 나타나지 않았다는 의미 → 물 없음/센서 문제로 간주
        logger.warn(
            f"[FLOW_DETECT] NO FLOW detected up to {moved_deg:.1f}deg. "
            f"Fallback to BASE_TILT_START_DEG={BASE_TILT_START_DEG}deg"
        )

        return BASE_TILT_START_DEG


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

        # 1) 포트에 물이 가득 있는 상태에서,
        #    수평(0deg)에서부터 천천히 기울여서
        #    '물이 실제로 나오기 시작하는 각도'를 감지한다.
        flow_start_deg = self.detect_initial_flow_angle()
        self.logger.info(
            f"[BLOOMING] detected flow_start_deg = {flow_start_deg:.2f}deg "
            f"(기존 BASE_TILT_START_DEG={BASE_TILT_START_DEG}deg 대신 사용)"
        )
        self.hold_horizontally(self.node, flow_start_deg)

        blooming_step = PourStep(
            water=40,
            speed="slow",
            circle_size="large",
            circle_speed="medium",
        )

        # 2) 기존 프로파일로 delta(추가 기울기)를 계산한다.
        (
            bloom_circle_radius,
            bloom_circle_speed_mode,
            prof_tilt_start_deg,
            prof_tilt_end_deg,
            bloom_tilt_time,
        ) = self.step_to_motion_params(blooming_step, prev_tilt_end_deg=0.0)

        profile_delta = prof_tilt_end_deg - prof_tilt_start_deg

        # 3) 실제 시작각은 flow_start_deg로 교체하고,
        #    profile_delta만큼 추가로 기울이도록 끝각도를 계산한다.
        bloom_tilt_start_deg = flow_start_deg
        bloom_tilt_end_deg = bloom_tilt_start_deg + profile_delta

        bloom_tilt_delta = bloom_tilt_end_deg - bloom_tilt_start_deg  # == profile_delta
        bloom_dx = X_COMP_SIGN * X_COMP_PER_DEG * bloom_tilt_delta
        bloom_dz = Z_COMP_SIGN * Z_COMP_PER_DEG * bloom_tilt_delta

        self.logger.info(
            f"[BLOOMING] tilt {bloom_tilt_start_deg:.1f}→{bloom_tilt_end_deg:.1f} "
            f"(Δ={bloom_tilt_delta:.1f}) -> X보정 dx={bloom_dx:.1f}mm, dz={bloom_dz:.1f}mm"
        )

        # X/Z 보정 먼저 적용
        shift_x_relative(bloom_dx, bloom_dz)

        # 4) 무게 기반 pour_over 호출
        final_angle = self.pour_over(
            node=self.node,
            circle_radius=bloom_circle_radius,
            circle_speed_mode=bloom_circle_speed_mode,
            tilt_start_deg=bloom_tilt_start_deg,
            tilt_end_deg=bloom_tilt_end_deg,
            tilt_time=bloom_tilt_time,
            water_amount=float(blooming_step.water),
            tilt_speed=blooming_step.speed,
        )

        # 5) 해당 각도에서 잠시 유지
        self.hold_horizontally(self.node, final_angle)
        self.logger.info(f"[BLOOMING] hold at {final_angle:.1f} deg")

        time.sleep(10.0)

        shift_x_relative(-bloom_dx, -bloom_dz)

        return final_angle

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
        self.move_to_home(self.node)
        self.publish_status("ready")
        self.dripper_grip_position(self.node, returning=True)

        # 1. 커피가루 컨테이너 픽업 -> 쏟기 -> 반납
        self.publish_status("preparing")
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

            step_adjustment = X_COMP_PER_DEG + (idx * 0.4)

            dx = X_COMP_SIGN * step_adjustment * tilt_delta
            dz = Z_COMP_SIGN * Z_COMP_PER_DEG * tilt_delta

            self.logger.info(
                f"[EXTRACT {idx}] tilt {tilt_start_deg:.1f}→{tilt_end_deg:.1f} (Δ={tilt_delta:.1f}) "
                f"-> X 보정 dx={dx:.1f}mm, dz={dz:.1f}mm"
            )

            shift_x_relative(dx, dz)

            final_angle = self.pour_over(
                node=self.node,
                circle_radius=circle_radius,
                circle_speed_mode=circle_speed_mode,
                tilt_start_deg=tilt_start_deg,
                tilt_end_deg=tilt_end_deg,
                tilt_time=tilt_time,
                water_amount=float(step.water),
                tilt_speed=step.speed,
            )

            self.hold_horizontally(self.node, final_angle)
            self.logger.info(f"[EXTRACT {idx}] hold at {final_angle:.1f} deg")
            time.sleep(10.0)

            shift_x_relative(-dx, -dz)

            prev_tilt_end_deg = final_angle

        self.logger.info("=== Recipe pouring DONE ===")

        # 5. 포트 반납 & 홈 복귀
        self.logger.info("[STEP] Drip pot: return & move home")
        self.port_grip_position(self.node, returning=True)

        # 6. 드리퍼 내려놓기
        self.dripper_grip_position(self.node, returning=False)

        self.move_to_home(self.node)

        self.logger.info("=== RecipeManager: 전체 레시피 수행 완료 ===")
        self.publish_status("done")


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
        1: {"water": 90, "speed": "slow", "circle_size": "medium", "circle_speed": "slow"},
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
