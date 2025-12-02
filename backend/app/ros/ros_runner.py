# backend/app/ros/ros_runner.py
import threading
import rclpy
from rclpy.executors import MultiThreadedExecutor

from app.ros.ros_interface import LoadcellSubscriber
from app.ros_bridge import BrewStatusNode

_executor_started = False


def start_ros_system():
    global _executor_started
    if _executor_started:
        return  # 두 번 실행 방지

    def ros_thread():
        rclpy.init()

        executor = MultiThreadedExecutor()

        # 여기에 ROS 노드 전부 등록
        loadcell = LoadcellSubscriber()
        status_node = BrewStatusNode()

        executor.add_node(loadcell)
        executor.add_node(status_node)

        executor.spin()

        loadcell.destroy_node()
        status_node.destroy_node()
        rclpy.shutdown()

    t = threading.Thread(target=ros_thread, daemon=True)
    t.start()

    _executor_started = True
