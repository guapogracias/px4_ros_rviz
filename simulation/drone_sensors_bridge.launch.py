"""
Launch GZ→ROS bridges for the iris_kdrone sensors.

This uses ros_gz_bridge's parameter_bridge with a YAML config to expose:
- /drone_1/sensors/lidar_0/scan   -> /drone_1/points          (PointCloud2)
- /drone_1/sensors/camera_front/* -> /drone_1/camera_front/*  (Image, CameraInfo)
- /drone_1/sensors/imu            -> /drone_1/imu             (Imu)
"""

import os

from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    # YAML config lives next to this launch file in the simulation/ directory.
    config_file = os.path.join(os.path.dirname(__file__), "drone_sensors_bridge.yaml")

    sensor_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        name="drone_sensors_bridge",
        namespace="",
        output="screen",
        parameters=[
            {
                "use_sim_time": True,
                "config_file": config_file,
            }
        ],
    )

    return LaunchDescription([sensor_bridge])




