#!/usr/bin/env python3
import time
import threading
from typing import Optional
from std_msgs.msg import Float32

import rclpy
from rclpy.node import Node
import DR_init

# =============================
# 로봇 기본 설정
# =============================
ROBOT_ID = "dsr01"
ROBOT_MODEL = "m0609"

DR_init.__dsr__id = ROBOT_ID
DR_init.__dsr__model = ROBOT_MODEL

# =============================
# 서클링(원호) 기본 프로파일
# =============================
BASE_VEL_X = [30.0, 62.48]    # Cartesian vel (medium)
BASE_ACC_X = [1000.0, 100.0]

SPEED_SCALE = {
    "slow":   0.7,
    "medium": 1.0,
    "fast":   1.3,
}

ANGLE = [360.0, 0.0]

# =============================
# 틸팅(J6) 기본 프로파일
# =============================
# 상한/하한
BASE_VEL_JNT_MAX = 15.0    # deg/s
BASE_ACC_JNT_MAX = 60.0    # deg/s^2
MIN_VEL_JNT = 2.0          # 너무 느려서 안 움직이는 것 방지
MIN_ACC_JNT = 10.0

# 시작각도로 맞출 때 사용하는 안전한 속도/가속도
START_TILT_VEL = 20.0
START_TILT_ACC = 80.0

ROBOT_API_LOCK = threading.Lock()

# =============================
# 로드셀 값 / 센서 상태
# =============================
LATEST_WEIGHT: float = 0.0
LAST_WEIGHT_TIME: float = 0.0
WEIGHT_SUB_INITIALIZED = False
WEIGHT_SENSOR_TIMEOUT = 1.0

def _loadcell_callback(msg: Float32):
    global LATEST_WEIGHT, LAST_WEIGHT_TIME
    LATEST_WEIGHT = msg.data
    LAST_WEIGHT_TIME = time.time()


def ensure_weight_subscription(node: Node):
    """필요할 때 한 번만 /loadcell_weight 구독을 세팅."""
    global WEIGHT_SUB_INITIALIZED
    if WEIGHT_SUB_INITIALIZED:
        return
    node.get_logger().info("[pouring] subscribe /loadcell_weight")
    node.create_subscription(Float32, "/loadcell_weight", _loadcell_callback, 10)
    WEIGHT_SUB_INITIALIZED = True


def is_weight_sensor_ok() -> bool:
    """최근에 들어온 무게가 있으면 센서 정상으로 간주."""
    if LAST_WEIGHT_TIME <= 0.0:
        return False
    return (time.time() - LAST_WEIGHT_TIME) < WEIGHT_SENSOR_TIMEOUT


def scale_profile(base_list, scale):
    return [v * scale for v in base_list]


def get_circle_pos_rel(radius_value: float):
    """
    반경에 따른 상대 좌표 두 점 생성.
    radius_value: mm 단위라고 가정 (10, 15, 20 ...)
    """
    x = radius_value
    pos1_rel = [x,  x, 0.0, 0.0, 0.0, 0.0]
    pos2_rel = [x, -x, 0.0, 0.0, 0.0, 0.0]
    return pos1_rel, pos2_rel


def run_circling(node, radius_value: float, speed_mode: str, stop_event: threading.Event):
    """
    써클링은 stop_event가 set 될 때까지 계속 movec 반복.
    - radius_value: 원 반경 (mm)
    - speed_mode  : slow / medium / fast
    """
    from DSR_ROBOT2 import (
        movec,
        DR_BASE,
        DR_MV_MOD_REL,
        DR_MV_RA_DUPLICATE,
    )

    logger = node.get_logger()

    if speed_mode not in SPEED_SCALE:
        logger.warn(f"[circling] invalid speed_mode '{speed_mode}', fallback to 'medium'")
        speed_mode = "medium"

    vel_scale = SPEED_SCALE[speed_mode]

    vel = scale_profile(BASE_VEL_X, vel_scale)
    acc = scale_profile(BASE_ACC_X, vel_scale)
    pos1_rel, pos2_rel = get_circle_pos_rel(radius_value)
    blend_radius = radius_value

    logger.info(
        f"[circling] start | radius={radius_value}mm, "
        f"speed_mode={speed_mode}(scale={vel_scale})"
    )
    logger.info(f"[circling] POS1_REL={pos1_rel}")
    logger.info(f"[circling] POS2_REL={pos2_rel}")
    logger.info(f"[circling] VEL={vel}, ACC={acc}")

    loop_count = 0
    while not stop_event.is_set():
        loop_count += 1
        logger.info(f"[circling] loop {loop_count}")
        with ROBOT_API_LOCK:
            movec(
                pos1_rel,
                pos2_rel,
                vel=vel,
                acc=acc,
                radius=blend_radius,
                ref=DR_BASE,
                mod=DR_MV_MOD_REL,
                angle=ANGLE,
                ra=DR_MV_RA_DUPLICATE,
            )

    logger.info(f"[circling] done after {loop_count} loops")


def run_tilting_time_based(
    node,
    tilt_delta_deg: float,
    total_time: float,
    stop_event: threading.Event,
):
    """
    stepwise 비동기 틸팅 함수 (J6, 상대).
    - tilt_delta_deg: 시작각도에서 최종각도까지의 차이 (end - start)
    - total_time    : 해당 각도만큼 기울이는 데 걸리는 목표 시간 (초)
    - stop_event    : 외부에서 True가 되면 조기 종료
    """
    from DSR_ROBOT2 import (
        amovej,
        DR_MV_MOD_REL,
        DR_MV_RA_DUPLICATE,
    )

    logger = node.get_logger()

    if abs(tilt_delta_deg) < 1e-3:
        logger.info("[tilt-time] delta ~ 0deg, skip")
        return 0.0

    if total_time <= 0.0:
        logger.warn(f"[tilt-time] total_time <= 0 ({total_time}), clamp to 1.0s")
        total_time = 1.0

    total_time = max(total_time, 1.0)

    N = max(int(abs(tilt_delta_deg) / 2.0), 10)
    step_angle = tilt_delta_deg / N
    step_time = total_time / N

    if step_time < 0.05:
        logger.warn(
            f"[tilt-time] step_time too small ({step_time:.3f}s), "
            "clamp to 0.05s and recalc N"
        )
        step_time = 0.05
        N = int(total_time / step_time)
        if N <= 0:
            N = 1
        step_angle = tilt_delta_deg / N

    avg_vel = abs(step_angle) / step_time
    vel = max(avg_vel * 1.5, MIN_VEL_JNT)
    vel = min(vel, BASE_VEL_JNT_MAX)

    acc = max(vel * 3.0, MIN_ACC_JNT)
    acc = min(acc, BASE_ACC_JNT_MAX)

    logger.info(
        f"[tilt-time] start | total_delta={tilt_delta_deg:.2f}deg, "
        f"total_time={total_time:.2f}s, steps={N}, "
        f"step_angle={step_angle:.2f}deg, step_time={step_time:.3f}s, "
        f"vel={vel:.2f}deg/s, acc={acc:.2f}deg/s^2"
    )

    moved = 0.0

    for i in range(N):
        if stop_event.is_set():
            logger.info(f"[tilt-time] stop at step {i}/{N}")
            break

        TILT_STEP = [0.0, 0.0, 0.0, 0.0, 0.0, step_angle]

        with ROBOT_API_LOCK:
            amovej(
                TILT_STEP,
                vel=vel,
                acc=acc,
                mod=DR_MV_MOD_REL,
                ra=DR_MV_RA_DUPLICATE,
            )

        moved += step_angle

        t_start = time.time()
        while (time.time() - t_start) < step_time:
            if stop_event.is_set():
                break
            time.sleep(0.01)

        if stop_event.is_set():
            break

    logger.info(f"[tilt-time] done, moved={moved:.2f}deg")
    return moved

TILT_STEP_DEG = {
    "slow": 0.4,
    "medium": 0.7,
    "fast": 1.0,
}

MAX_TILT_ABS_DEG = 50.0

EARLY_STOP_RATIO = 0.8

NO_WATER_MIN_DELTA_G = 10.0
NO_WATER_ANGLE_THRESHOLD_DEG = 20.0
NO_WATER_MIN_TIME_SEC = 5.0

def run_tilting_weight_based(
    node: Node,
    tilt_start_deg: float,
    water_amount_g: float,
    tilt_speed: str,
    stop_event: threading.Event,
) -> float:
    """
    - tilt_start_deg: 현재 각도 기준 (상대)
    - water_amount_g: 이 단계에서 추가로 부을 양 (g)
    - tilt_speed: "slow"/"medium"/"fast"
    센서가 정상이라고 가정하고, 목표 무게(조기 정지 비율 반영) 도달 시 stop_event set.
    return: 최종 각도 (tilt_start_deg + Δ)
    """
    from DSR_ROBOT2 import (
        amovej,
        DR_MV_MOD_REL,
        DR_MV_RA_DUPLICATE,
    )

    logger = node.get_logger()

    if tilt_speed not in TILT_STEP_DEG:
        logger.warn(f"[tilt-weight] invalid tilt_speed '{tilt_speed}', fallback to 'medium'")
        tilt_speed = "medium"

    base_step_angle = TILT_STEP_DEG[tilt_speed]
    base_step_angle = max(0.1, min(base_step_angle, 3.0))  # safety

    global LATEST_WEIGHT
    start_weight = LATEST_WEIGHT

    # ✅ overshoot 보정을 위해 목표 무게를 살짝 줄여서 사용
    effective_water = water_amount_g * EARLY_STOP_RATIO
    target_weight = start_weight + effective_water
    tol = 1.0  # ±1g

    logger.info(
        f"[tilt-weight] start | start_weight={start_weight:.2f}g, "
        f"water={water_amount_g:.1f}g, eff_water={effective_water:.1f}g, "
        f"target={target_weight:.2f}g, speed={tilt_speed}, "
        f"step_angle={base_step_angle:.2f}deg"
    )

    moved_deg = 0.0
    first_move_time: float | None = None

    while not stop_event.is_set():
        current_w = LATEST_WEIGHT
        weight_inc = current_w - start_weight

        # ✅ 목표 도달 체크 (조기 stop 비율 반영된 target)
        if current_w >= (target_weight - tol):
            logger.info(
                f"[tilt-weight] target reached: current={current_w:.2f}g, "
                f"target={target_weight:.2f}g (raw target={start_weight + water_amount_g:.2f}g)"
            )
            break

        # ✅ 최대 기울기 안전 제한
        total_tilt = abs(tilt_start_deg + moved_deg)
        if total_tilt >= MAX_TILT_ABS_DEG:
            logger.warn(
                f"[tilt-weight] reached max tilt angle "
                f"{tilt_start_deg + moved_deg:.1f}deg, stop for safety"
            )
            break

        # ✅ 물 부족(노 플로우) 감지:
        #  - 일정 각도 이상 기울었고
        #  - 충분한 시간 동안 시도했는데
        #  - 무게 증가가 거의 없으면 에러 처리
        now = time.time()
        if first_move_time is not None:
            elapsed = now - first_move_time
            if (
                elapsed > NO_WATER_MIN_TIME_SEC
                and total_tilt >= NO_WATER_ANGLE_THRESHOLD_DEG
                and weight_inc < NO_WATER_MIN_DELTA_G
            ):
                logger.error(
                    f"[tilt-weight] NO WATER? elapsed={elapsed:.1f}s, "
                    f"tilt={total_tilt:.1f}deg, "
                    f"weight_inc={weight_inc:.2f}g < {NO_WATER_MIN_DELTA_G}g. "
                    "Stop tilting and mark as error."
                )
                stop_event.set()
                break

        # ✅ 남은 무게에 따라 step angle 살짝 줄이기 (마지막에 더 촘촘하게 제어)
        remaining = max(0.0, (target_weight - tol) - current_w)
        if water_amount_g > 0:
            scale = max(0.3, min(1.0, remaining / water_amount_g * 1.2))
        else:
            scale = 1.0
        step_angle = base_step_angle * scale

        TILT_STEP = [0.0, 0.0, 0.0, 0.0, 0.0, step_angle]

        with ROBOT_API_LOCK:
            amovej(
                TILT_STEP,
                vel=BASE_VEL_JNT_MAX * 0.8,
                acc=BASE_ACC_JNT_MAX * 0.8,
                mod=DR_MV_MOD_REL,
                ra=DR_MV_RA_DUPLICATE,
            )

        if first_move_time is None:
            first_move_time = time.time()

        moved_deg += step_angle

        # ✅ 기다리는 동안에도 무게 변화를 더 자주 확인
        t_start = time.time()
        while (time.time() - t_start) < 0.10:  # 100ms
            if stop_event.is_set():
                break

            current_w = LATEST_WEIGHT
            weight_inc = current_w - start_weight

            if current_w >= (target_weight - tol):
                logger.info(
                    f"[tilt-weight] target reached during wait: "
                    f"current={current_w:.2f}g, target={target_weight:.2f}g"
                )
                stop_event.set()
                break

            time.sleep(0.01)

    final_angle = tilt_start_deg + moved_deg
    logger.info(
        f"[tilt-weight] done, final_angle={final_angle:.2f}deg, "
        f"weight_inc={LATEST_WEIGHT - start_weight:.2f}g"
    )
    return final_angle

def pour_over(
    node: Node,
    circle_radius: float,
    circle_speed_mode: str,
    tilt_start_deg: float,
    tilt_end_deg: float,
    tilt_time: float,
    *,
    water_amount: Optional[float] = None,
    tilt_speed: Optional[str] = None,
) -> float:
    """
    통합 인터페이스:
      - circle_radius, circle_speed_mode: 써클링 프로파일
      - tilt_start_deg, tilt_end_deg, tilt_time: 기존 시간/각도 기반 파라미터 (fallback 용)
      - water_amount, tilt_speed: 무게 기반 pour에 사용할 파라미터
    return:
      - 실제 최종 각도 (deg, 상대 기준. 다음 단계의 시작 각도로 사용)
    """
    from DSR_ROBOT2 import (
        movej,
        DR_MV_MOD_REL,
        DR_MV_RA_DUPLICATE,
    )

    logger = node.get_logger()
    ensure_weight_subscription(node)

    # 시작 각도로 맞추기 (상대 movej)
    START_DELTA = [0.0, 0.0, 0.0, 0.0, 0.0, tilt_start_deg]
    logger.info(
        f"[combo] start | circle_radius={circle_radius}, speed={circle_speed_mode}, "
        f"tilt_start={tilt_start_deg}, tilt_end={tilt_end_deg}, tilt_time={tilt_time}, "
        f"water_amount={water_amount}, tilt_speed={tilt_speed}"
    )

    with ROBOT_API_LOCK:
        movej(
            START_DELTA,
            vel=START_TILT_VEL,
            acc=START_TILT_ACC,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )

    stop_event = threading.Event()
    final_angle: float = tilt_end_deg  # default (fallback에서 사용)

    # 써클링 쓰레드
    def circle_task():
        try:
            run_circling(node, circle_radius, circle_speed_mode, stop_event)
        except Exception as e:
            logger.error(f"[circling] error: {e}")
            stop_event.set()

    # 틸팅 쓰레드
    def tilt_task():
        nonlocal final_angle
        try:
            # 1) 무게 기반 사용 조건:
            #   - water_amount, tilt_speed가 들어왔고
            #   - 센서 업데이트가 정상이라면
            if (
                water_amount is not None
                and tilt_speed is not None
                and is_weight_sensor_ok()
            ):
                logger.info("[combo] using WEIGHT-BASED tilting")
                final_angle = run_tilting_weight_based(
                    node=node,
                    tilt_start_deg=tilt_start_deg,
                    water_amount_g=water_amount,
                    tilt_speed=tilt_speed,
                    stop_event=stop_event,
                )
            else:
                logger.warn("[combo] using TIME/ANGLE fallback tilting")
                delta = tilt_end_deg - tilt_start_deg
                moved = run_tilting_time_based(
                    node=node,
                    tilt_delta_deg=delta,
                    total_time=tilt_time,
                    stop_event=stop_event,
                )
                final_angle = tilt_start_deg + moved
        except Exception as e:
            logger.error(f"[tilt] error: {e}")
        finally:
            stop_event.set()

    t_circle = threading.Thread(target=circle_task, daemon=True)
    t_tilt = threading.Thread(target=tilt_task, daemon=True)

    t_circle.start()
    t_tilt.start()

    t_tilt.join()
    stop_event.set()
    t_circle.join()

    logger.info(f"[combo] all done, final_angle={final_angle:.2f}deg")
    return final_angle

def hold_horizontally(node: Node, current_deg: float):
    from DSR_ROBOT2 import (
        movej,
        posj,
        DR_MV_MOD_REL,
        DR_MV_RA_DUPLICATE,
    )

    logger = node.get_logger()
    logger.info(f"[hold] restoring tilted angle by {-current_deg:.2f}deg")

    RESTORE_POSJ = posj(0.0, 0.0, 0.0, 0.0, 0.0, current_deg * -1.0)
    with ROBOT_API_LOCK:
        movej(
            RESTORE_POSJ,
            vel=START_TILT_VEL,
            acc=START_TILT_ACC,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )

def main(args=None):
    rclpy.init(args=args)
    node = rclpy.create_node("coffee_motion", namespace=ROBOT_ID)
    DR_init.__dsr__node = node

    from DSR_ROBOT2 import set_robot_mode, ROBOT_MODE_AUTONOMOUS

    # --- 모드 설정은 한 번만 ---
    with ROBOT_API_LOCK:
        set_robot_mode(ROBOT_MODE_AUTONOMOUS)

    # 파라미터 선언
    node.declare_parameter("circle_radius", 10.0)          # mm 단위: 10, 15, 20 ...
    node.declare_parameter("circle_speed_mode", "medium")  # slow / medium / fast

    node.declare_parameter("tilt_start_deg", 10.0)         # 시작 각도 (상대, deg)
    node.declare_parameter("tilt_end_deg", 40.0)           # 최종 각도 (상대, deg)
    node.declare_parameter("tilt_time", 8.0)               # 시작→최종까지 걸리는 시간 (sec)

    circle_radius = node.get_parameter("circle_radius").get_parameter_value().double_value
    circle_speed_mode = node.get_parameter("circle_speed_mode").get_parameter_value().string_value

    tilt_start_deg = node.get_parameter("tilt_start_deg").get_parameter_value().double_value
    tilt_end_deg = node.get_parameter("tilt_end_deg").get_parameter_value().double_value
    tilt_time = node.get_parameter("tilt_time").get_parameter_value().double_value

    try:
        pour_over(
            node=node,
            circle_radius=circle_radius,
            circle_speed_mode=circle_speed_mode,
            tilt_start_deg=tilt_start_deg,
            tilt_end_deg=tilt_end_deg,
            tilt_time=tilt_time,
        )
        hold_horizontally(node, tilt_end_deg)
    except KeyboardInterrupt:
        node.get_logger().info("Interrupted by user")
    except Exception as e:
        node.get_logger().error(f"Unexpected error: {e}")
    finally:
        rclpy.shutdown()


if __name__ == "__main__":
    main()
