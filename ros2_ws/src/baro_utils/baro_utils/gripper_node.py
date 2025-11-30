#!/usr/bin/env python3
import time

import rclpy
from rclpy.node import Node
import DR_init

# 로봇 설정 상수 (필요에 따라 수정)
ROBOT_ID = "dsr01"
ROBOT_MODEL = "m0609"
ROBOT_TCP = "GripperDA_v1"
ROBOT_TOOL = "Tool Weight"
VEL = 60
ACC = 60
DR_init.__dsr__id = ROBOT_ID
DR_init.__dsr__model = ROBOT_MODEL


def initialize_robot():
    """로봇의 Tool과 TCP를 설정"""
    from DSR_ROBOT2 import set_tool, set_tcp
    # Tool과 TCP 설정
    set_tool(ROBOT_TCP)
    set_tcp(ROBOT_TOOL)
    # 설정된 설정값 출력
    print("#"*50)
    print("Initializing robot with the following settings:")
    print(f"ROBOT_ID: {ROBOT_ID}")
    print(f"ROBOT_MODEL: {ROBOT_MODEL}")
    print(f"ROBOT_TCP: {ROBOT_TCP}")
    print(f"ROBOT_TOOL: {ROBOT_TOOL}")
    print(f"VELOCITY: {VEL}")
    print(f"ACC: {ACC}")
    print("#"*50)

def setup_gripper(node: Node):
    """
    외부에서 호출하는 초기 세팅 함수.
    1) DR_init 에 ROS2 node 연결
    2) Tool/TCP 설정 실행
    """
    DR_init.__dsr__node = node
    initialize_robot()

def is_gripper_closed() -> bool:
    """
    현재 그리퍼가 '닫힌 상태'인지 디지털 출력으로 판단.
    예시는:
      - DO1=1, DO2=0 → CLOSE
      - DO1=0, DO2=1 → OPEN
    구조라고 가정.

    실제 로봇 설정에 맞게 논리는 조정해야 함.
    """
    from DSR_ROBOT2 import get_digital_output  # DR_init.__dsr__node 설정 후에만 호출

    # DO1, DO2 상태 읽기
    do1 = get_digital_output(1)  # 0 or 1
    do2 = get_digital_output(2)

    print(f"[is_gripper_closed] DO1={do1}, DO2={do2}")

    # 예시 로직: DO1=1 & DO2=0 이면 닫힘
    if do1 == 1 and do2 == 0:
        return True
    # DO1=0 & DO2=1 이면 열림
    if do1 == 0 and do2 == 1:
        return False

    # 그 외 상태는 애매하니까 '닫힘'으로 간주하거나 필요시 조정
    return True

def open_gripper():
    from DSR_ROBOT2 import set_digital_output

    set_digital_output(1,0)
    set_digital_output(2,1)
    print("Grip opened")

    time.sleep(1.0)

def close_gripper():
    from DSR_ROBOT2 import set_digital_output
    
    set_digital_output(1,1)
    set_digital_output(2,0)
    print("Grip closed")

    time.sleep(1.0)

def main(args=None):
    rclpy.init(args=args)
    node = rclpy.create_node("gripper_node", namespace=ROBOT_ID)

    try:
        setup_gripper(node)

        print("Performing grip test...")
        for i in range(3):
            print(f"Cycle {i+1}")
            open_gripper()
            close_gripper()
        print("Grip test done.")

    except KeyboardInterrupt:
        print("\nNode interrupted by user. Shutting down...")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == "__main__":
    main()