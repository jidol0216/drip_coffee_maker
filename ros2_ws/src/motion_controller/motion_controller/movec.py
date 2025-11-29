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

# 두 번째, 세 번째 점 (상대 posx)
POS1_REL = [10.0,  10.0, 0.0, 0.0, 0.0, 0.0]   # 두 번째 점 (시작점 기준)
POS2_REL = [10.0, -10.0, 0.0, 0.0, 0.0, 0.0]   # 세 번째 점 (POS1 기준)

# 속도 / 가속도 / 기타 옵션
VEL = [30.0, 62.48]
ACC = [1000.0, 249.90]
RADIUS = 10.0
ANGLE = [360.0, 0.0]   # [angle1, angle2]  (원 전체 한 바퀴 = 360deg)


def main(args=None):
    rclpy.init(args=args)
    node = rclpy.create_node("movec_rel", namespace=ROBOT_ID)
    DR_init.__dsr__node = node

    # DSR_ROBOT2 함수 및 상수는 노드 생성 후 import
    from DSR_ROBOT2 import (
        movej,
        movec,
        posj,
        posx,
        set_robot_mode,
        ROBOT_MODE_AUTONOMOUS,
        DR_BASE,
        DR_MV_MOD_REL,
        DR_MV_RA_DUPLICATE,
        DR_MV_ORI_FIXED,
        DR_MV_APP_NONE,
    )

    try:
        node.get_logger().info("MoveC REL: start")

        # 1) 자율 모드 설정
        set_robot_mode(ROBOT_MODE_AUTONOMOUS)


        # 3) 상대 좌표를 posx 객체로 생성
        p1_rel = posx(*POS1_REL)
        p2_rel = posx(*POS2_REL)

        node.get_logger().info(f"P1_REL: {POS1_REL}")
        node.get_logger().info(f"P2_REL: {POS2_REL}")

        # 원호 3번 반복
        for i in range(3):
            node.get_logger().info(f"MoveC REL: loop {i+1}/3")
            movec(
                POS1_REL,
                POS2_REL,
                vel=VEL,
                acc=ACC,
                radius=RADIUS,
                ref=DR_BASE,
                mod=DR_MV_MOD_REL,       # 상대좌표 모드
                angle=ANGLE,
                ra=DR_MV_RA_DUPLICATE,
            )


        node.get_logger().info("MoveC REL: done")

    except KeyboardInterrupt:
        node.get_logger().info("Interrupted by user")
    except Exception as e:
        node.get_logger().error(f"Unexpected error: {e}")
    finally:
        rclpy.shutdown()


if __name__ == "__main__":
    main()
