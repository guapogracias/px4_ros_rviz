import rclpy
from rclpy.node import Node

from sensor_msgs.msg import Image
from visualization_msgs.msg import Marker
from geometry_msgs.msg import Point

import cv2
from cv_bridge import CvBridge
import numpy as np


class CameraColorDetector(Node):
    """Minimal CV node: watches the front RGB camera and publishes a marker
    where a chosen color blob is seen. This does not affect SLAM or control.
    """

    def __init__(self):
        super().__init__("camera_color_detector")

        # Parameters
        self.declare_parameter("image_topic", "/drone_1/sensors/camera_0/color/image")
        self.declare_parameter("target_h_min", 0)
        self.declare_parameter("target_h_max", 10)
        self.declare_parameter("min_area", 500)

        image_topic = self.get_parameter("image_topic").get_parameter_value().string_value
        self._h_min = int(self.get_parameter("target_h_min").get_parameter_value().integer_value)
        self._h_max = int(self.get_parameter("target_h_max").get_parameter_value().integer_value)
        self._min_area = int(self.get_parameter("min_area").get_parameter_value().integer_value)

        self._bridge = CvBridge()

        # Subscribe to RGB image
        self._sub = self.create_subscription(
            Image, image_topic, self.image_callback, 10
        )

        # Publish a simple sphere marker in the camera frame so you can see detections in RViz.
        self._marker_pub = self.create_publisher(Marker, "color_blob_marker", 10)

        self.get_logger().info(
            f"camera_color_detector: listening on {image_topic}, "
            f"H in [{self._h_min}, {self._h_max}], min_area={self._min_area}"
        )

    def image_callback(self, msg: Image) -> None:
        # Convert to OpenCV image
        try:
            cv_image = self._bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
        except Exception as e:
            self.get_logger().warn(f"Failed to convert image: {e}")
            return

        # Convert to HSV and threshold on a simple hue band (e.g., red-ish objects).
        hsv = cv2.cvtColor(cv_image, cv2.COLOR_BGR2HSV)
        lower = np.array([self._h_min, 100, 100], dtype=np.uint8)
        upper = np.array([self._h_max, 255, 255], dtype=np.uint8)
        mask = cv2.inRange(hsv, lower, upper)

        # Find contours and keep the largest blob.
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            # No detection: publish a marker with 0 alpha to "hide" it.
            self._publish_marker(None, msg.header.frame_id)
            return

        largest = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(largest)
        if area < self._min_area:
            self._publish_marker(None, msg.header.frame_id)
            return

        M = cv2.moments(largest)
        if M["m00"] <= 0.0:
            self._publish_marker(None, msg.header.frame_id)
            return

        cx = int(M["m10"] / M["m00"])
        cy = int(M["m01"] / M["m00"])

        # Normalized image coordinates (center of image is (0,0)).
        h, w = cv_image.shape[:2]
        nx = (cx - w / 2.0) / (w / 2.0)
        ny = -(cy - h / 2.0) / (h / 2.0)

        # For now, just visualize as a small sphere one meter in front of the camera,
        # shifted by the normalized image coordinates. This is for RViz only.
        self._publish_marker((nx, ny), msg.header.frame_id)

    def _publish_marker(self, norm_xy, frame_id: str) -> None:
        marker = Marker()
        marker.header.frame_id = frame_id
        marker.header.stamp = self.get_clock().now().to_msg()
        marker.ns = "camera_color_detector"
        marker.id = 0
        marker.type = Marker.SPHERE
        marker.action = Marker.ADD

        if norm_xy is None:
            # Hide marker
            marker.scale.x = 0.0
            marker.scale.y = 0.0
            marker.scale.z = 0.0
            marker.color.a = 0.0
        else:
            nx, ny = norm_xy
            marker.pose.position = Point(x=1.0, y=float(nx), z=float(ny))
            marker.scale.x = 0.1
            marker.scale.y = 0.1
            marker.scale.z = 0.1
            marker.color.r = 1.0
            marker.color.g = 0.0
            marker.color.b = 0.0
            marker.color.a = 0.8

        self._marker_pub.publish(marker)


def main(args=None):
    rclpy.init(args=args)
    node = CameraColorDetector()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()



