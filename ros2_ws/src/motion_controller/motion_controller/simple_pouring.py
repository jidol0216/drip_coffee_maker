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

def main(args=None):
    rclpy.init(args=args)
    node = rclpy.create_node("simple_pouring", namespace=ROBOT_ID)
    DR_init.__dsr__node = node

    from baro_utils.go_home import move_to_home
    from baro_utils.gripper_node import (
        setup_gripper,
        is_gripper_closed,
        open_gripper,
        close_gripper,
    )
    from motion_controller.posing_node import (
        grounds_grip_position,
        grounds_pour_position,
        port_grip_position,
        dripping_position,
    )
    from motion_controller.pouring_node import pour_over, hold_horizontally

    # 파라미터 선언
    node.declare_parameter("circle_radius", 10.0)       # mm 단위: 10, 15, 20 ...
    node.declare_parameter("circle_speed_mode", "medium")  # slow / medium / fast

    node.declare_parameter("tilt_start_deg", 10.0)      # 시작 각도 (상대, deg)
    node.declare_parameter("tilt_end_deg", 20.0)        # 최종 각도 (상대, deg)
    node.declare_parameter("tilt_time", 20.0)            # 시작→최종까지 걸리는 시간 (sec)

    circle_radius = node.get_parameter("circle_radius").get_parameter_value().double_value
    circle_speed_mode = node.get_parameter("circle_speed_mode").get_parameter_value().string_value

    tilt_start_deg = node.get_parameter("tilt_start_deg").get_parameter_value().double_value
    tilt_end_deg = node.get_parameter("tilt_end_deg").get_parameter_value().double_value
    tilt_time = node.get_parameter("tilt_time").get_parameter_value().double_value

    logger = node.get_logger()

    try:
        # 홈위치로 이동 및 그리퍼 오픈
        setup_gripper(node)
        if is_gripper_closed():
            open_gripper()
        move_to_home(node)

        logger.info("=== Simple Dripping Test START ===")

        # 1. 커피가루 컨테이너 픽업 -> 쏟기 -> 반납
        logger.info("[TEST] Grounds: pickup -> pour -> return")

        grounds_grip_position(node, returning=False)
        close_gripper()
        grounds_pour_position(node)
        grounds_grip_position(node, returning=True)

        # 2. 드립포트 픽업 -> 드리핑 -> 반납
        logger.info("[TEST] Port: pickup -> dripping -> return")

        port_grip_position(node, returning=False)
        close_gripper()
        dripping_position(node)
        pour_over(
            node=node,
            circle_radius=circle_radius,
            circle_speed_mode=circle_speed_mode,
            tilt_start_deg=tilt_start_deg,
            tilt_end_deg=tilt_end_deg,
            tilt_time=tilt_time,
        )
        hold_horizontally(node, tilt_end_deg)
        port_grip_position(node, returning=True)
        move_to_home(node)

        logger.info("=== Simple Dripping Test DONE ===")
    except KeyboardInterrupt:
        node.get_logger().info("Interrupted by user")
    except Exception as e:
        node.get_logger().error(f"Unexpected error: {e}")
    finally:
        rclpy.shutdown()

if __name__ == "__main__":
    main()
