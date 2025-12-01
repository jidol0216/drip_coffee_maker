#!/usr/bin/env python3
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
# 공용 속도 / 가속도 프로파일
# =============================

# 직선/포즈 이동용 (movel)
LIN_VEL = [100.0, 200.0]   # v1, v2
LIN_ACC = [100.0, 100.0]  # a1, a2

# 관절 이동용 (movej)
JNT_VEL = 100.0            # deg/s
JNT_ACC = 200.0           # deg/s^2


def grounds_grip_position(node, returning: bool = False):
    """
    커피가루 컨테이너 쪽 포즈로 이동하는 함수.

    returning=False:
      - '커피가루 그립 준비 위치'까지 이동 (컨테이너 잡기 직전 위치)

    returning=True:
      - 커피가루를 쏟고 난 뒤 컨테이너를 다시 제자리로 반납하기 위한
        '그립 준비 위치'로 복귀
    """
    from DSR_ROBOT2 import (
        movej,
        posj,
        DR_BASE,
        DR_MV_MOD_ABS,
        DR_MV_RA_DUPLICATE,
    )

    from baro_utils.gripper_node import open_gripper

    logger = node.get_logger()

    GROUNDS_READY_POSJ = posj(-31.46, 63.65, 53.28, 88.98, 93.52, -24.92)
    GOURNDS_GRIP_POSJ = posj(-17.66, 64.76, 50.46, 94.90, 81.14, -23.86)

    if not returning:
        logger.info("[pose] Move to grounds grip position")
        movej(
            GROUNDS_READY_POSJ,
            vel=JNT_VEL,
            acc=JNT_ACC,
            mod=DR_MV_MOD_ABS,
            ra=DR_MV_RA_DUPLICATE,
        )

        movej(
            GOURNDS_GRIP_POSJ,
            vel=JNT_VEL,
            acc=JNT_ACC,
            mod=DR_MV_MOD_ABS,
            ra=DR_MV_RA_DUPLICATE,
        )
    else:
        logger.info("[pose] Return grounds container to position")
        movej(
            GOURNDS_GRIP_POSJ,
            vel=JNT_VEL,
            acc=JNT_ACC,
            mod=DR_MV_MOD_ABS,
            ra=DR_MV_RA_DUPLICATE,
        )

        open_gripper()

        movej(
            GROUNDS_READY_POSJ,
            vel=JNT_VEL,
            acc=JNT_ACC,
            mod=DR_MV_MOD_ABS,
            ra=DR_MV_RA_DUPLICATE,
        )
    
def grounds_pour_position(node):
    """
    커피가루 컨테이너를 실제로 집어서 쏟는 위치까지 이동하고,
    다시 원래 준비 위치로 돌아오기까지의 '포지션 로직'만 담당.
    """
    from DSR_ROBOT2 import (
        movej,
        movel,
        posx,
        posj,
        DR_BASE,
        DR_MV_MOD_ABS,
        DR_MV_MOD_REL,
        DR_MV_RA_DUPLICATE,
    )

    logger = node.get_logger()

    # ===== 포즈 정의 =====
    LIFT_UP = posx(0.0, 0.0, 150.0, 0.0, 0.0, 0.0)

    GROUNDS_POUR_POSX = posx(715.73, -20.76, 308.18, 75.50, 90.89, 90.51)

    POUR_TILT_DELTA_J = posj(0.0, 0.0, 0.0, 0.0, 0.0, -150.0)
    POUR_TILT_UNDO_J = posj(0.0, 0.0, 0.0, 0.0, 0.0, 150.0)

    STAY_AWAY = posx(0.0, -150.0, 0.0, 0.0, 0.0, 0.0)

    logger.info("[pose] Grounds pour sequence start")

    # 1) 위로 150mm 들기
    logger.info("[pose] -> LIFT UP 150mm")
    movel(
        LIFT_UP,
        vel=LIN_VEL,
        acc=LIN_ACC,
        ref=DR_BASE,
        mod=DR_MV_MOD_REL,
        ra=DR_MV_RA_DUPLICATE,
    )

    # 2) 쏟기 포지션으로 이동
    logger.info("[pose] -> POUR posx")
    movel(
        GROUNDS_POUR_POSX,
        vel=LIN_VEL,
        acc=LIN_ACC,
        ref=DR_BASE,
        mod=DR_MV_MOD_ABS,
        ra=DR_MV_RA_DUPLICATE,
    )

    # 3) J6 회전으로 쏟기
    logger.info("[pose] -> TILT to pour (J6 -150deg)")
    movej(
        POUR_TILT_DELTA_J,
        vel=JNT_VEL,
        acc=JNT_ACC,
        mod=DR_MV_MOD_REL,
        ra=DR_MV_RA_DUPLICATE,
    )

    # 4) 다시 각도 복귀
    logger.info("[pose] -> TILT UNDO (J6 +150deg)")
    movej(
        POUR_TILT_UNDO_J,
        vel=JNT_VEL,
        acc=JNT_ACC,
        mod=DR_MV_MOD_REL,
        ra=DR_MV_RA_DUPLICATE,
    )

    # 1) 옆으로 150mm 빠지기
    logger.info("[pose] -> STAY AWAY 150mm")
    movel(
        STAY_AWAY,
        vel=LIN_VEL,
        acc=LIN_ACC,
        ref=DR_BASE,
        mod=DR_MV_MOD_REL,
        ra=DR_MV_RA_DUPLICATE,
    )

    logger.info("[pose] Grounds pour sequence done")


def port_grip_position(node, returning: bool = False):
    """
    드립포트(포트)를 잡으러 가거나, 다시 제자리에 반납하는 포지션 이동.
    """
    from DSR_ROBOT2 import (
        movel,
        posx,
        DR_BASE,
        DR_MV_MOD_ABS,
        DR_MV_MOD_REL,
        DR_MV_RA_DUPLICATE,
    )
    from baro_utils.gripper_node import open_gripper

    logger = node.get_logger()

    PORT_START_POSX = posx(442.25, -67.36, 200.0, 90.16, 94.27, -179.70)

    OFFSET_Y_PLUS = posx(0.0, 50.0, 0.0, 0.0, 0.0, 0.0)
    OFFSET_Y_MINUS = posx(0.0, -50.0, 0.0, 0.0, 0.0, 0.0)

    OFFSET_X_MINUS = posx(-120.0, 0.0, 0.0, 0.0, 0.0, 0.0)

    OFFSET_Z_MINUS = posx(0.0, 0.0, -220.0, 0.0, 0.0, 0.0)

    if not returning:
        logger.info("[pose] Port grip sequence (pickup) start")

        # 1) 포트 시작 위치로 이동
        logger.info("[pose] -> PORT START posx")
        movel(
            PORT_START_POSX,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_ABS,
            ra=DR_MV_RA_DUPLICATE,
        )

        # 2) y축 50mm 접근
        logger.info("[pose] -> +Y 50mm")
        movel(
            OFFSET_Y_PLUS,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )

        logger.info("[pose] Port grip (pickup) sequence done")
    else:
        logger.info("[pose] Port grip sequence (return) start")

        # 1) x축 -120mm (드립 포지션에서 뒤로)
        logger.info("[pose] -> -X 120mm (from drip pos)")
        movel(
            OFFSET_X_MINUS,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )

        logger.info("[pose] -> -Z 220mm")
        movel(
            OFFSET_Z_MINUS,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )

        open_gripper()

        # 3) y축 -50mm 뒤로 빠져서 시작 위치로 복귀
        logger.info("[pose] -> -Y 50mm (back to PORT START posx)")
        movel(
            OFFSET_Y_MINUS,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )

        logger.info("[pose] Port grip (return) sequence done")


def dripping_position(node):
    """
    현재 포트를 들고 START+Y 위치에 있다고 가정하고,
    드리퍼 상단 드리핑 위치로 이동.
    """
    from DSR_ROBOT2 import (
        movel,
        posx,
        DR_BASE,
        DR_MV_MOD_REL,
        DR_MV_RA_DUPLICATE,
    )

    logger = node.get_logger()

    OFFSET_Z_PLUS = posx(0.0, 0.0, 220.0, 0.0, 0.0, 0.0)
    OFFSET_X_PLUS = posx(120.0, 0.0, 0.0, 0.0, 0.0, 0.0)

    # 위로 220mm 들어 올리기
    logger.info("[pose] -> +Z 220mm")
    movel(
        OFFSET_Z_PLUS,
        vel=LIN_VEL,
        acc=LIN_ACC,
        ref=DR_BASE,
        mod=DR_MV_MOD_REL,
        ra=DR_MV_RA_DUPLICATE,
    )

    logger.info("[pose] Move to DRIPPING position (+X 100mm)")
    movel(
        OFFSET_X_PLUS,
        vel=LIN_VEL,
        acc=LIN_ACC,
        ref=DR_BASE,
        mod=DR_MV_MOD_REL,
        ra=DR_MV_RA_DUPLICATE,
    )
    logger.info("[pose] Now at DRIPPING position")

def shift_x_relative(dx_mm: float):
    from DSR_ROBOT2 import (
        movel,
        posx,
        DR_BASE,
        DR_MV_MOD_REL,
        DR_MV_RA_DUPLICATE,
    )

    """TCP 기준 X축으로 dx_mm 만큼 상대 이동 (mm). 0이면 패스."""
    if abs(dx_mm) < 1e-3:
        return

    target = posx(
        dx_mm,
        0.0,
        0.0,
        0.0, 0.0, 0.0,
    )

    movel(
        target,
        vel=LIN_VEL,
        acc=LIN_ACC,
        ref=DR_BASE,
        mod=DR_MV_MOD_REL,
        ra=DR_MV_RA_DUPLICATE,
    )


def main(args=None):
    rclpy.init(args=args)
    node = rclpy.create_node("posing_node", namespace=ROBOT_ID)
    DR_init.__dsr__node = node

    from DSR_ROBOT2 import set_robot_mode, ROBOT_MODE_AUTONOMOUS
    from baro_utils.gripper_node import setup_gripper, is_gripper_closed, open_gripper, close_gripper

    logger = node.get_logger()

    set_robot_mode(ROBOT_MODE_AUTONOMOUS)

    setup_gripper(node)
    if is_gripper_closed():
        open_gripper()

    logger.info("=== Posing Node Test START ===")

    # 1. 커피가루 컨테이너 픽업 -> 쏟기 -> 반납
    logger.info("[TEST] Grounds: pickup -> pour -> return")

    grounds_grip_position(node, returning=False)
    close_gripper()
    grounds_pour_position(node)
    grounds_grip_position(node, returning=True)

    # 2. 드립포트 픽업 -> 드리핑 위치 -> 반납
    logger.info("[TEST] Port: pickup -> dripping -> return")

    port_grip_position(node, returning=False)
    close_gripper()
    dripping_position(node)
    port_grip_position(node, returning=True)

    logger.info("=== Posing Node Test DONE ===")

    rclpy.shutdown()


if __name__ == "__main__":
    main()
