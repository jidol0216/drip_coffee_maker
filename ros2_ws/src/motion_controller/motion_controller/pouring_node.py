#!/usr/bin/env python3
import time
import threading

import rclpy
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
# vel/acc는 여기 값을 상한선(클램프)처럼 사용
BASE_VEL_JNT_MAX = 45.0   # deg/s
BASE_ACC_JNT_MAX = 150.0  # deg/s^2
MIN_VEL_JNT = 5.0         # 너무 느려서 안 움직이는거 방지
MIN_ACC_JNT = 20.0

# 시작각도로 맞출 때 사용하는 안전한 속도/가속도
START_TILT_VEL = 20.0
START_TILT_ACC = 80.0

ROBOT_API_LOCK = threading.Lock()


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


def run_tilting(
    node,
    tilt_delta_deg: float,
    total_time: float,
    stop_event: threading.Event,
):
    """
    비동기 틸팅 함수 (J6, 상대).
    - tilt_delta_deg: 시작각도에서 최종각도까지의 차이 (end - start)
    - total_time    : 해당 각도만큼 기울이는 데 걸리는 목표 시간 (초)
    - stop_event    : 외부에서 True가 되면 조기 종료 (보통 circling에서 사용)
    """
    from DSR_ROBOT2 import (
        amovej,
        DR_MV_MOD_REL,
        DR_MV_RA_DUPLICATE,
    )

    logger = node.get_logger()

    if total_time <= 0.0:
        logger.warn(f"[tilt] total_time <= 0 ({total_time}), clamp to 1.0s")
        total_time = 1.0

    # 너무 짧으면 위험하니 최소 0.5초
    effective_time = max(total_time, 0.5)

    # 평균 속도 = 각도 / 시간
    avg_vel = abs(tilt_delta_deg) / effective_time  # deg/s

    # vel은 avg_vel 근처로, 하한/상한 클램프
    vel = avg_vel * 1.2
    vel = max(vel, MIN_VEL_JNT)
    vel = min(vel, BASE_VEL_JNT_MAX)

    # acc는 vel의 몇 배, 역시 클램프
    acc = vel * 3.0
    acc = max(acc, MIN_ACC_JNT)
    acc = min(acc, BASE_ACC_JNT_MAX)

    logger.info(
        f"[tilt] start | delta={tilt_delta_deg:.2f}deg, "
        f"effective_time={effective_time:.2f}s, "
        f"vel={vel:.2f}deg/s, acc={acc:.2f}deg/s^2"
    )

    TILT_DELTA = [0.0, 0.0, 0.0, 0.0, 0.0, tilt_delta_deg]

    with ROBOT_API_LOCK:
        amovej(
            TILT_DELTA,
            vel=vel,
            acc=acc,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )

    start_time = time.time()
    while not stop_event.is_set() and (time.time() - start_time) < effective_time:
        time.sleep(0.05)

    logger.info("[tilt] done (one-way)")


def pour_over(
    node,
    circle_radius: float,
    circle_speed_mode: str,
    tilt_start_deg: float,
    tilt_end_deg: float,
    tilt_time: float,
):
    """
    최종 인터페이스:
      - 써클링: 반경(circle_radius), 속도(circle_speed_mode)
      - 틸팅  : 시작각(tilt_start_deg), 최종각(tilt_end_deg), 시간(tilt_time)

    동작 순서:
      1) J6를 tilt_start_deg 만큼 먼저 기울여서 시작 각도로 맞춤 (동기 movej)
      2) 써클링 쓰레드 시작 (stop_event 볼 때까지 반복)
      3) 틸팅 쓰레드 시작 (start -> end 를 tilt_time 동안 기울임)
      4) 틸팅이 끝나면 stop_event set → 써클링도 마지막 루프 마치고 종료
    """
    from DSR_ROBOT2 import (
        movej,
        DR_MV_MOD_REL,
        DR_MV_RA_DUPLICATE,
    )

    logger = node.get_logger()
    logger.info(
        f"[combo] start | circle_radius={circle_radius}, "
        f"circle_speed={circle_speed_mode}, "
        f"tilt_start={tilt_start_deg}deg, tilt_end={tilt_end_deg}deg, "
        f"tilt_time={tilt_time}s"
    )

    # 1) 먼저 시작 각도로 J6 맞추기 (상대 movej, 동기)
    start_delta = tilt_start_deg
    START_DELTA = [0.0, 0.0, 0.0, 0.0, 0.0, start_delta]

    logger.info(f"[combo] pre-tilt to start angle: {tilt_start_deg}deg")
    with ROBOT_API_LOCK:
        movej(
            START_DELTA,
            vel=START_TILT_VEL,
            acc=START_TILT_ACC,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )
    logger.info("[combo] pre-tilt done, start circling + timed tilting")

    # 2) 써클링 & 틸팅 동시 시작
    stop_event = threading.Event()

    # 써클링 쓰레드: stop_event가 set될 때까지 계속 원 그리기
    def circle_task():
        try:
            run_circling(node, circle_radius, circle_speed_mode, stop_event)
        except Exception as e:
            logger.error(f"[circling] error: {e}")
            stop_event.set()

    # 틸팅 쓰레드: start->end 까지 기울이고 끝나면 stop_event set
    def tilt_task():
        try:
            delta = tilt_end_deg - tilt_start_deg
            run_tilting(node, delta, tilt_time, stop_event)
        except Exception as e:
            logger.error(f"[tilt] error: {e}")
        finally:
            stop_event.set()

    t_circle = threading.Thread(target=circle_task, daemon=True)
    t_tilt = threading.Thread(target=tilt_task, daemon=True)

    t_circle.start()
    t_tilt.start()

    t_tilt.join()   # 틸팅 끝날 때까지 기다림
    stop_event.set()
    t_circle.join()

    logger.info("[combo] circling + tilt all done")

def hold_horizontally(node, current_deg):
    from DSR_ROBOT2 import (
        movej,
        posj,
        DR_MV_MOD_REL,
        DR_MV_RA_DUPLICATE,
    )

    logger = node.get_logger()
    logger.info(f"Restoring tilted angle to -{current_deg}")

    RESTORE_POSJ = posj(0.0, 0.0, 0.0, 0.0, 0.0, current_deg * -1.0)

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
    node.declare_parameter("circle_radius", 10.0)       # mm 단위: 10, 15, 20 ...
    node.declare_parameter("circle_speed_mode", "medium")  # slow / medium / fast

    node.declare_parameter("tilt_start_deg", 10.0)      # 시작 각도 (상대, deg)
    node.declare_parameter("tilt_end_deg", 60.0)        # 최종 각도 (상대, deg)
    node.declare_parameter("tilt_time", 8.0)            # 시작→최종까지 걸리는 시간 (sec)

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
