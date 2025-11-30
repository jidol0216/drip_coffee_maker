#!/usr/bin/env python3
import time

import rclpy
from rclpy.node import Node
import DR_init

from baro_utils.gripper_node import setup_gripper, is_gripper_closed, open_gripper

# 로봇 설정 상수 (gripper_node와 동일하게 맞추기)
ROBOT_ID = "dsr01"
ROBOT_MODEL = "m0609"

# 홈 위치 설정 (Doosan TP에서 설정한 홈 인덱스/이름에 맞게 수정)
HOME_POS_INDEX = 0  # 기본 홈(예: Home 0), 필요하면 바꿔쓰기
VEL = 60
ACC = 60


def move_to_home(node: Node):
    from DSR_ROBOT2 import (
        get_digital_output,
        change_operation_speed,
        movej,
    )

    node.get_logger().info("Checking gripper state before moving home...")

    if is_gripper_closed():
        node.get_logger().info("Gripper seems CLOSED → Opening gripper first.")
        open_gripper()
        time.sleep(0.5)
    else:
        node.get_logger().info("Gripper already OPEN.")

    # === 커스텀 홈 Joint Pose ===
    CUSTOM_HOME_JOINT = [0, 0, 90, 0, 90, 0]

    node.get_logger().info(f"Moving to custom HOME joint pose: {CUSTOM_HOME_JOINT}")

    change_operation_speed(VEL)
    movej(CUSTOM_HOME_JOINT, VEL, ACC)

    node.get_logger().info("Custom home movej command sent.")



def main(args=None):
    rclpy.init(args=args)
    node = rclpy.create_node("go_home", namespace=ROBOT_ID)

    try:
        # DSR / Tool / TCP / 그리퍼 설정 (gripper_node 유틸 재사용)
        setup_gripper(node)

        # 홈으로 이동
        move_to_home(node)

    except KeyboardInterrupt:
        node.get_logger().info("Interrupted by user. Shutting down...")
    except Exception as e:
        node.get_logger().error(f"Unexpected error: {e}")
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
