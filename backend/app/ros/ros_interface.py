import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32

latest_weight = 0.0   # 여기 저장됨


class LoadcellSubscriber(Node):
    def __init__(self):
        super().__init__("loadcell_subscriber")
        self.subscription = self.create_subscription(
            Float32,
            "/loadcell_weight",
            self.callback,
            10
        )

    def callback(self, msg: Float32):
        global latest_weight
        latest_weight = msg.data
        self.get_logger().info(f"[ROS] Weight received: {latest_weight}")
