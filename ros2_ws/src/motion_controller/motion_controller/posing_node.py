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
LIN_VEL = [150.0, 300.0]   # v1, v2
LIN_ACC = [150.0, 150.0]  # a1, a2

# 관절 이동용 (movej)
JNT_VEL = 150.0            # deg/s
JNT_ACC = 300.0           # deg/s^2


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
        movel,
        posx,
        DR_BASE,
        DR_MV_MOD_ABS,
        DR_MV_RA_DUPLICATE,
    )

    from baro_utils.gripper_node import open_gripper, close_gripper

    logger = node.get_logger()

    GROUNDS_READY_POSX = posx(580.58, -326.50, 161.50, 58.13, 91.27, 91.36)
    GOURNDS_GRIP_POSX = posx(650.49, -219.69, 159.19, 58.53, 91.29, 91.41)

    if not returning:
        logger.info("[pose] Move to grounds grip position")
        movel(
            GROUNDS_READY_POSX,
            vel=LIN_VEL,
            acc=LIN_ACC,
            mod=DR_MV_MOD_ABS,
            ra=DR_MV_RA_DUPLICATE,
        )

        movel(
            GOURNDS_GRIP_POSX,
            vel=LIN_VEL,
            acc=LIN_ACC,
            mod=DR_MV_MOD_ABS,
            ra=DR_MV_RA_DUPLICATE,
        )

        close_gripper()

    else:
        logger.info("[pose] Return grounds container to position")
        movel(
            GOURNDS_GRIP_POSX,
            vel=LIN_VEL,
            acc=LIN_ACC,
            mod=DR_MV_MOD_ABS,
            ra=DR_MV_RA_DUPLICATE,
        )

        open_gripper()

        movel(
            GROUNDS_READY_POSX,
            vel=LIN_VEL,
            acc=LIN_ACC,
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
    LIFT_UP = posx(0.0, 0.0, 200.0, 0.0, 0.0, 0.0)

    GROUNDS_POUR_POSX = posx(741.89, 64.87, 333.07, 75.35, 92.97, 91.14)

    POUR_TILT_DELTA_J = posj(0.0, 0.0, 0.0, 0.0, 0.0, -150.0)
    POUR_TILT_UNDO_J = posj(0.0, 0.0, 0.0, 0.0, 0.0, 150.0)

    STAY_AWAY = posx(0.0, -150.0, 0.0, 0.0, 0.0, 0.0)

    logger.info("[pose] Grounds pour sequence start")

    # 1) 위로 200mm 들기
    logger.info("[pose] -> LIFT UP 200mm")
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
    from baro_utils.gripper_node import open_gripper, close_gripper

    logger = node.get_logger()

    PORT_START_POSX = posx(423.64, -99.57, 212.29, 88.36, 92.53, 177.04)
    PORT_RETURN_POSX = posx(423.64, -19.57, 405.29, 88.36, 92.53, 177.04)

    OFFSET_Y_PLUS = posx(0.0, 80.0, 0.0, 0.0, 0.0, 0.0)
    OFFSET_Y_MINUS = posx(0.0, -80.0, 0.0, 0.0, 0.0, 0.0)

    OFFSET_Z_MINUS = posx(0.0, 0.0, -200.0, 0.0, 0.0, 0.0)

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

        # 2) y축 70mm 접근
        logger.info("[pose] -> +Y 70mm")
        movel(
            OFFSET_Y_PLUS,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )

        close_gripper()

        logger.info("[pose] Port grip (pickup) sequence done")
    else:
        logger.info("[pose] Port grip sequence (return) start")

        # 1) 포트 반납 시작
        logger.info("[pose] -> Port returning...")
        movel(
            PORT_RETURN_POSX,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_ABS,
            ra=DR_MV_RA_DUPLICATE,
        )

        # 2) 포트 반납 완료
        logger.info("[pose] Port returned")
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
        DR_MV_MOD_ABS,
        DR_MV_MOD_REL,
        DR_MV_RA_DUPLICATE,
    )

    logger = node.get_logger()

    OFFSET_Z_PLUS = posx(0.0, 0.0, 220.0, 0.0, 0.0, 0.0)
    DRIPPING_POSITION = posx(566.10, 46.81, 413.46, 86.58, 93.14, 177.64)

     # z축 220mm 들기
    logger.info("[pose] -> +Z 220mm")
    movel(
        OFFSET_Z_PLUS,
        vel=LIN_VEL,
        acc=LIN_ACC,
        ref=DR_BASE,
        mod=DR_MV_MOD_REL,
        ra=DR_MV_RA_DUPLICATE,
    )

    # 드립 위치로 이동
    logger.info("[pose] Move to DRIPPING position")
    movel(
        DRIPPING_POSITION,
        vel=LIN_VEL,
        acc=LIN_ACC,
        ref=DR_BASE,
        mod=DR_MV_MOD_ABS,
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
    DRIPPER_ON_SERVER = posx(693.17, 16.56, 263.73, 86.96, 89.91, -0.21)
    DRIPPER_ON_FLOOR = posx(488.11, -215.47, 154.07, 86.80, 89.85, -0.46)

    # 상대 이동량 (상대 좌표, posx) 
    GRIP_START_POSX = posx(0.0, 30.0, 0.0, 0.0, 0.0, 0.0)
    LIFT_UP_50MM_Z = posx(0.0, 0.0, 50.0, 0.0, 0.0, 0.0)
    MOVE_DOWN_X_Y = posx(-202.00, -222.00, 0.0, 0.0, 0.0, 0.0)
    DROP_DOWN_TO_FLOOR = posx(0.0, 0.0, -160.0, 0.0, 0.0, 0.0)

    SERVER_SAFE_ZONE = posx(0.0, 50.0, 0.0, 0.0, 0.0, 0.0)
    GRIP_START_2_POSX = posx(0.0, 40.0, 0.0, 0.0, 0.0, 0.0)
    LIFT_UP_160MM_Z = posx(0.0, 0.0, 160.0, 0.0, 0.0, 0.0)
    MOVE_UP_X_Y = posx(202.0, 222.0, 0.0, 0.0, 0.0, 0.0)
    DROP_DOWN_TO_SURVER = posx(0.0, 0.0, -50.0, 0.0, 0.0, 0.0)

    MOVE_TO_SAFE_ZONE = posx(0.0, -70.0, 0.0, 0.0, 0.0, 0.0)
    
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
            MOVE_DOWN_X_Y,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )

        # 6) Z축 -130mm (하강 - 지면까지)
        logger.info("[pose] -> MOVE DOWN 130mm (Z-)")
        movel(
            DROP_DOWN_TO_FLOOR,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )

        # 7) 그립 오픈
        logger.info("[gripper] -> Open gripper to release object")
        open_gripper()

        # 8) 안전거리 확보용
        logger.info("[pose] -> MOVE DOWN 50mm (Y-)")
        movel(
            MOVE_TO_SAFE_ZONE,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_ABS,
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
        
        # 2) Y축 40mm
        logger.info("[pose] -> DROP DOWN 300mm (Z- to floor)")
        movel(
            GRIP_START_2_POSX,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )

        # 3) 그립
        logger.info("[gripper] -> Close gripper to grab object")
        close_gripper()
        
        # 4) Z축 160mm 상승 (상대 이동)
        logger.info("[pose] -> LIFT UP 160mm (Z+ for clearance)")
        movel(
            LIFT_UP_160MM_Z,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )
        # 5) X축 202mm, Y축 222mm (상승)
        logger.info("[pose] -> MOVE UP 202mm (X+), 222mm (Y+)")
        movel(
            MOVE_UP_X_Y,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )
        # 6) 컵 위로 랜딩
        logger.info("[pose] Drop down to server")
        movel(
            DROP_DOWN_TO_SURVER,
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
            MOVE_TO_SAFE_ZONE,
            vel=LIN_VEL,
            acc=LIN_ACC,
            ref=DR_BASE,
            mod=DR_MV_MOD_REL,
            ra=DR_MV_RA_DUPLICATE,
        )
        logger.info("[pose] Custom Drop sequence (Return) done")



def shift_x_relative(dx_mm: float, dz_mm: float):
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
        dz_mm,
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

    dripper_grip_position(node, returning=True)

    # 1. 커피가루 컨테이너 픽업 -> 쏟기 -> 반납
    logger.info("[TEST] Grounds: pickup -> pour -> return")

    grounds_grip_position(node, returning=False)
    grounds_pour_position(node)
    grounds_grip_position(node, returning=True)

    # 2. 드립포트 픽업 -> 드리핑 위치 -> 반납
    logger.info("[TEST] Port: pickup -> dripping -> return")

    port_grip_position(node, returning=False)
    dripping_position(node)
    port_grip_position(node, returning=True)

    # 3. 드립퍼 픽업 -> 랜딩 위치 -> 반납
    logger.info("[TEST] Custom Grip and Drop sequence (Bool)")
    
    dripper_grip_position(node, returning=False)

    logger.info("=== Posing Node Test DONE ===")

    rclpy.shutdown()


if __name__ == "__main__":
    main()
