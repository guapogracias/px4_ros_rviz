"""
Spawn the iris_kdrone model into Gazebo using ros_gz_sim.

This is a simplified replacement for the Husky-specific Clearpath robot
spawner. It assumes that:

- The SDF model `iris_kdrone/model.sdf` lives in this package's `simulation/`
  directory.
- The Gazebo world is already running (e.g. via `gz_sim_drone.launch.py`).

Usage (once installed in a ROS 2 package):

    ros2 launch <your_pkg> robot_spawn_drone.launch.py namespace:=drone_1
"""

import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


ARGUMENTS = [
    DeclareLaunchArgument(
        'namespace',
        default_value='drone_1',
        description='ROS namespace for the drone (e.g. drone_1).',
    ),
    DeclareLaunchArgument(
        'x',
        default_value='0.0',
        description='Initial X position of the drone.',
    ),
    DeclareLaunchArgument(
        'y',
        default_value='0.0',
        description='Initial Y position of the drone.',
    ),
    DeclareLaunchArgument(
        'z',
        default_value='1.0',
        description='Initial Z position of the drone.',
    ),
    DeclareLaunchArgument(
        'yaw',
        default_value='0.0',
        description='Initial yaw (in radians) of the drone.',
    ),
]


def generate_launch_description():
    namespace = LaunchConfiguration('namespace')
    x = LaunchConfiguration('x')
    y = LaunchConfiguration('y')
    z = LaunchConfiguration('z')
    yaw = LaunchConfiguration('yaw')

    # Path to the iris_kdrone SDF model inside this simulation/ directory.
    model_path = os.path.join(os.path.dirname(__file__), 'iris_kdrone', 'model.sdf')

    spawn_drone = Node(
        package='ros_gz_sim',
        executable='create',
        namespace=namespace,
        name='spawn_drone',
        output='screen',
        arguments=[
            '-name', 'iris_kdrone',
            '-file', model_path,
            '-x', x,
            '-y', y,
            '-z', z,
            '-Y', yaw,
        ],
    )

    ld = LaunchDescription(ARGUMENTS)
    ld.add_action(spawn_drone)
    return ld



