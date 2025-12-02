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
# 상한/하한
BASE_VEL_JNT_MAX = 15.0    # deg/s
BASE_ACC_JNT_MAX = 60.0    # deg/s^2
MIN_VEL_JNT = 2.0          # 너무 느려서 안 움직이는 것 방지
MIN_ACC_JNT = 10.0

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
        logger.info("[tilt-step] delta ~ 0deg, skip tilting")
        return

    if total_time <= 0.0:
        logger.warn(f"[tilt] total_time <= 0 ({total_time}), clamp to 1.0s")
        total_time = 1.0

    # 너무 짧으면 위험하니 최소 1초
    total_time = max(total_time, 1.0)

    # 단계 수 결정: 각 step당 2~3deg 정도가 되도록
    # 최소 10스텝 이상
    N = max(int(abs(tilt_delta_deg) / 2.0), 10)
    step_angle = tilt_delta_deg / N
    step_time = total_time / N

    # 너무 짧은 스텝 간격은 0.05s 이상으로
    if step_time < 0.05:
        logger.warn(
            f"[tilt-step] step_time too small ({step_time:.3f}s), "
            "clamp to 0.05s and recalc N"
        )
        step_time = 0.05
        N = int(total_time / step_time)
        if N <= 0:
            N = 1
        step_angle = tilt_delta_deg / N

    # 속도/가속도 계산 (step 기준)
    # 한 step에서 step_angle을 step_time 안에 보낼 수 있을 정도의 속도
    avg_vel = abs(step_angle) / step_time  # deg/s
    vel = avg_vel * 1.5                    # 약간 여유
    vel = max(vel, MIN_VEL_JNT)
    vel = min(vel, BASE_VEL_JNT_MAX)

    acc = vel * 3.0
    acc = max(acc, MIN_ACC_JNT)
    acc = min(acc, BASE_ACC_JNT_MAX)

    logger.info(
        f"[tilt-step] start | total_delta={tilt_delta_deg:.2f}deg, "
        f"total_time={total_time:.2f}s, steps={N}, "
        f"step_angle={step_angle:.2f}deg, step_time={step_time:.3f}s, "
        f"vel={vel:.2f}deg/s, acc={acc:.2f}deg/s^2"
    )

    for i in range(N):
        if stop_event.is_set():
            logger.info(f"[tilt-step] stop_event set, break at step {i}/{N}")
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

        # step_time 동안 대기 (중간에 stop_event 체크)
        t_start = time.time()
        while (time.time() - t_start) < step_time:
            if stop_event.is_set():
                break
            time.sleep(0.01)

    logger.info("[tilt-step] done")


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
      2) 써클링 쓰레드 시작 (stop_event 볼 때까지 계속 원 그리기)
      3) 틸팅 쓰레드 시작 (start -> end 를 tilt_time 동안 여러 step으로 나누어 기울임)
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

    # 1) 시작 각도로 J6 맞추기 (상대 movej, 동기)
    START_DELTA = [0.0, 0.0, 0.0, 0.0, 0.0, tilt_start_deg]

    logger.info(f"[combo] pre-tilt to start angle: {tilt_start_deg}deg")
    with ROBOT_API_LOCK:
        movej(
            START_DELTA,
            vel=START_TILT_VEL,
            acc=START_TILT_ACC,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )
    logger.info("[combo] pre-tilt done, start circling + stepwise tilting")

    # 2) 써클링 & 틸팅 동시 시작
    stop_event = threading.Event()

    # 써클링 쓰레드: stop_event가 set될 때까지 계속 원 그리기
    def circle_task():
        try:
            run_circling(node, circle_radius, circle_speed_mode, stop_event)
        except Exception as e:
            logger.error(f"[circling] error: {e}")
            stop_event.set()

    # 틸팅 쓰레드: start->end 까지 stepwise로 기울이고 끝나면 stop_event set
    def tilt_task():
        try:
            delta = tilt_end_deg - tilt_start_deg
            run_tilting(node, delta, tilt_time, stop_event)
        except Exception as e:
            logger.error(f"[tilt-step] error: {e}")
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
