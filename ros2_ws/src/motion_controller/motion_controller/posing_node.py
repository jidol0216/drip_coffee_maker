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

    PORT_START_POSX = posx(432.25, -67.36, 200.0, 90.16, 94.27, -179.70)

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
    OFFSET_X_PLUS = posx(115.0, 0.0, 0.0, 0.0, 0.0, 0.0)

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

def dripper_grip_position(node, returning: bool = False):
    """
    Bool 값으로 동작을 분리하여 실행하는 사용자 정의 그립 및 드롭 시퀀스.

    returning=False (기본 동작):
      1. GRIP_START_POSX로 이동 후 그립.
      2. Z축 100mm 상승.
      3. Y축 200mm 하강.
      
    returning=True (복귀 동작):
      1. Z축 300mm 하강 (물체 내려놓을 위치).
      2. 그립 해제.
      3. Z축 300mm 상승 (복귀 준비).
    """
    from DSR_ROBOT2 import (
        movel,
        posx,
        DR_BASE,
        DR_MV_MOD_ABS,
        DR_MV_MOD_REL,
        DR_MV_RA_DUPLICATE,
    )
    from baro_utils.gripper_node import close_gripper, open_gripper

    logger = node.get_logger()

    # ====== 1. 포즈 및 이동량 정의 (전역 변수 LIN_VEL/LIN_ACC 사용) ======
    
    # 물체를 잡을 초기 절대 위치 (절대 좌표, posx)
    DRIPPER_ON_SERVER = posx(663.210, -67.850, 235.820, 88.68, 91.65, 179.94)
    DRIPPER_ON_FLOOR = posx(513.210, -227.850, 155.820, 88.68, 91.65, 179.94)

    # 상대 이동량 (상대 좌표, posx)
    GRIP_START_POSX = posx(0.0, 40.0, 0.0, 0.0, 0.0, 0.0) # Y축 +40mm (접근용)
    LIFT_UP_50MM_Z = posx(0.0, 0.0, 50.0, 0.0, 0.0, 0.0)    # Z축 +50mm (상승)
    MOVE_DOWN_150MM_X_Y = posx(-155.0, -145.0, 0.0, 0.0, 0.0, 0.0) # X축 -150mm, Y축 -1500mm (하강)    
    DROP_DOWN_130MM_Z = posx(0.0, 0.0, -130.0, 0.0, 0.0, 0.0) # Z축 -130mm (하강 - 지면까지)
    DROP_SAFE_50MM_Y = posx(0.0, -50.0, 0.0, 0.0, 0.0, 0.0) # Y축 -50mm (안전거리 확보용)
    DROP_SAFE_2_50MM_Y = posx(0.0, 50.0, 0.0, 0.0, 0.0, 0.0) # Y축 -50mm (안전거리 확보용)   
    GRIP_START_2_POSX = posx(0.0, -40.0, 0.0, 0.0, 0.0, 0.0) # Y축 -40mm (접근용)
    LIFT_DOWN_50MM_Z = posx(0.0, 0.0, -50.0, 0.0, 0.0, 0.0)    # Z축 -50mm (하강)
    MOVE_UP_150MM_X_Y = posx(160.0, 150.0, 0.0, 0.0, 0.0, 0.0) # X축 150mm, Y축 150mm (상승)    
    DROP_UP_130MM_Z = posx(0.0, 0.0, 130.0, 0.0, 0.0, 0.0) # Z축 130mm (지면에서 + 상승)
    
    # ====== 2. 로봇 동작 시퀀스 (Bool 값으로 분기) ======

    if not returning:
        # **물체를 잡는 단계 (Pickup and Pre-positioning)**
        logger.info("[pose] Custom Grip sequence (Pickup) start")

        # 1) 물체 잡을 대기 위치로 이동 (절대 이동)
        logger.info("[pose] -> Move to GRIP START posx")
        movel(
            DRIPPER_ON_SERVER,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_ABS,
            ra=DR_MV_RA_DUPLICATE,
        )

        # 2) 물체 잡을 위치로 이동 (상대 이동)
        logger.info("[pose] -> Move to GRIP START posx")
        movel(
            GRIP_START_POSX,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )

        # 3) 물체 그립
        logger.info("[gripper] -> Close gripper to grab object")
        close_gripper()

        # 4) Z축으로 50mm 상승 (상대 이동)
        logger.info("[pose] -> LIFT UP 50mm (Z+)")
        movel(
            LIFT_UP_50MM_Z,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )

        # 5) X축 -150mm, Y축 -150mm (하강)
        logger.info("[pose] -> MOVE DOWN 150mm (X-), 150mm (Y-)")
        movel(
            MOVE_DOWN_150MM_X_Y,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )

        # 6) Z축 -130mm (하강 - 지면까지)
        logger.info("[pose] -> MOVE DOWN 130mm (Z-)")
        movel(
            DROP_DOWN_130MM_Z,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )

        # 7) 그립 오픈
        logger.info("[gripper] -> Open gripper to release object")
        open_gripper()

        # 8) Y축 -50mm (안전거리 확보용)
        logger.info("[pose] -> MOVE DOWN 50mm (Y-)")
        movel(
            DROP_SAFE_50MM_Y,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )

        logger.info("[pose] Driper Grip sequence (Pickup) done. Ready for Drop.")

    else:
        # **물체를 내려놓는 단계 (Dropping and Return)**
        logger.info("[pose] Custom Drop sequence (Return) start")

        # 1) 물체 잡을 대기 위치로 이동 (절대 이동)
        logger.info("[pose] -> Move to GRIP START posx")
        movel(
            DRIPPER_ON_FLOOR,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_ABS,
            ra=DR_MV_RA_DUPLICATE,
        )
        
        # 2) Y축 50mm (안전거리 확보용)
        logger.info("[pose] -> DROP DOWN 300mm (Z- to floor)")
        movel(
            DROP_SAFE_2_50MM_Y,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )

        # 3) 그립
        logger.info("[gripper] -> Close gripper to grab object")
        close_gripper()
        
        # 4) 안전을 위해 Z축 130mm 상승 (상대 이동)
        logger.info("[pose] -> LIFT UP 300mm (Z+ for clearance)")
        movel(
            DROP_UP_130MM_Z,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )
        # 5) X축 150mm, Y축 150mm (상승)
        logger.info("[pose] -> MOVE UP 150mm (X+), 150mm (Y+)")
        movel(
            MOVE_UP_150MM_X_Y,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )
        # 6) Z축 -50mm (하강)
        logger.info("[pose] -> LIFT DOWN 50mm (Z-)")
        movel(
            LIFT_DOWN_50MM_Z,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )
        # 7) 그립 해제
        logger.info("[gripper] -> Open gripper to release object")
        open_gripper()

        # 8) Y축 -40mm (안전거리 확보용)
        logger.info("[pose] -> Move to GRIP START posx")
        movel(
            GRIP_START_2_POSX,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )
        logger.info("[pose] Custom Drop sequence (Return) done")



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

    # dripper_grip_position(node, returning=True)

    # 1. 커피가루 컨테이너 픽업 -> 쏟기 -> 반납
    logger.info("[TEST] Grounds: pickup -> pour -> return")

    grounds_grip_position(node, returning=False)
    # close_gripper()
    # grounds_pour_position(node)
    # grounds_grip_position(node, returning=True)

    # # 2. 드립포트 픽업 -> 드리핑 위치 -> 반납
    # logger.info("[TEST] Port: pickup -> dripping -> return")

    # port_grip_position(node, returning=False)
    # close_gripper()
    # dripping_position(node)
    # port_grip_position(node, returning=True)

    # # 3. 드립퍼 픽업 -> 랜딩 위치 -> 반납
    # logger.info("[TEST] Custom Grip and Drop sequence (Bool)")
    
    # dripper_grip_position(node, returning=False)

    # logger.info("=== Posing Node Test DONE ===")

    rclpy.shutdown()


if __name__ == "__main__":
    main()
