import math
import time

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist


class DroneSimpleMotion(Node):
    """
    Very simple open-loop motion node for the simulated drone.

    It publishes a Twist on /drone_1/cmd_vel for a short sequence:
      - take off (up)
      - move forward
      - move sideways
      - hover, then stop

    NOTE: This will only move the drone if there is something in the
    simulation subscribing to /drone_1/cmd_vel (e.g. a velocity controller
    plugin or PX4 offboard bridge). If nothing listens on that topic,
    the drone will not move, but the node itself will still run.
    """

    def __init__(self):
        super().__init__("drone_simple_motion")
        self.publisher_ = self.create_publisher(Twist, "/drone_1/cmd_vel", 10)
        self.get_logger().info("drone_simple_motion: starting motion sequence")
        self._run_sequence()

    def _publish_twist(self, vx=0.0, vy=0.0, vz=0.0, yaw_rate=0.0, duration=2.0):
        twist = Twist()
        twist.linear.x = float(vx)
        twist.linear.y = float(vy)
        twist.linear.z = float(vz)
        twist.angular.z = float(yaw_rate)

        end_time = time.time() + duration
        rate = self.create_rate(20.0)  # 20 Hz
        while rclpy.ok() and time.time() < end_time:
            self.publisher_.publish(twist)
            try:
                rate.sleep()
            except Exception:
                break

    def _run_sequence(self):
        # Give some time for connections to establish.
        time.sleep(1.0)

        # 1) Take off: go up to roughly 3 m (open-loop).
        # With vz=1.0 m/s for 3 s, the drone will climb to ~3 m in sim.
        self.get_logger().info("Takeoff: up to ~3 m")
        self._publish_twist(vz=1.0, duration=3.0)

        # 2) Move forward along +X.
        self.get_logger().info("Forward")
        self._publish_twist(vx=0.8, duration=4.0)

        # 3) Strafe left in +Y.
        self.get_logger().info("Strafe left")
        self._publish_twist(vy=0.8, duration=4.0)

        # 4) Small yaw rotation while hovering.
        self.get_logger().info("Rotate")
        self._publish_twist(vz=0.0, yaw_rate=0.4, duration=3.0)

        # 5) Stop and hover (publish zero twist briefly).
        self.get_logger().info("Stop")
        self._publish_twist(vx=0.0, vy=0.0, vz=0.0, yaw_rate=0.0, duration=1.0)

        self.get_logger().info("drone_simple_motion: sequence complete")


def main(args=None):
    rclpy.init(args=args)
    node = DroneSimpleMotion()
    # Spin just to keep the node alive during the sequence.
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()


