# backend/app/ros_bridge.py
from __future__ import annotations

import subprocess
from typing import List
import threading

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from .schemas import PourStep

_last_status: Optional[str] = None
_started = False

class BrewStatusNode(Node):
    def __init__(self):
        super().__init__("brew_status_bridge")
        self.subscription = self.create_subscription(
            String,
            "/dsr01/brew_status",  # namespace 포함 최종 토픽
            self.status_callback,
            10,
        )

    def status_callback(self, msg: String):
        global _last_status
        _last_status = msg.data
        self.get_logger().info(f"[BRIDGE] status={msg.data}")

def build_ros_params_from_steps(steps: List[PourStep]) -> list[str]:
    """
    PourStep 리스트를 recipe_manager에 넘길 ROS 파라미터 형식으로 변환.

    결과 예:
      ["--ros-args",
       "-p", "step1.water:=60",
       "-p", "step1.speed:=medium",
       "-p", "step1.circle_size:=medium",
       "-p", "step1.circle_speed:=fast",
       "-p", "step2.water:=80",
       ...]
    """
    ros_args: list[str] = []

    # 안전하게 앞 3단계까지만 사용 (레시피 스펙이 3차 추출 고정이니까)
    for idx, step in enumerate(steps[:3], start=1):
        prefix = f"step{idx}"

        # DB에는 water가 str로 되어 있어서 int로 한 번 변환 시도
        try:
            water_int = int(step.water)
        except ValueError:
            # 잘못된 값이면 60ml 기본으로
            water_int = 60

        ros_args.extend(
            [
                "-p",
                f"{prefix}.water:={water_int}",
                "-p",
                f"{prefix}.speed:={step.speed}",
                "-p",
                f"{prefix}.circle_size:={step.circleSize}",
                "-p",
                f"{prefix}.circle_speed:={step.circleSpeed}",
            ]
        )

    if not ros_args:
        return []

    # 처음에 한 번만 --ros-args 붙이고 뒤에 -p들 붙이기
    return ["--ros-args", *ros_args]


def start_recipe_brew(steps: List[PourStep]) -> int:
    """
    ros2 run baro_bringup recipe_manager 를 레시피 스텝과 함께 실행.
    비동기로 프로세스를 시작하고, PID를 반환한다.
    """

    base_cmd = ["ros2", "run", "baro_bringup", "recipe_manager"]
    ros_args = build_ros_params_from_steps(steps)
    cmd = base_cmd + ros_args

    # 주의: backend를 실행하는 쉘에서 반드시
    #   source /opt/ros/humble/setup.bash
    #   source ~/ros2_ws/install/setup.bash
    # 가 되어 있어야 ros2 명령이 정상 동작함.
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    return proc.pid

def start_status_listener():
    global _started
    if _started:
        return

    def _spin():
        rclpy.init()
        node = BrewStatusNode()
        rclpy.spin(node)
        node.destroy_node()
        rclpy.shutdown()

    t = threading.Thread(target=_spin, daemon=True)
    t.start()
    _started = True


def get_last_status() -> Optional[str]:
    return _last_status