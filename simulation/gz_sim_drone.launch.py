"""
Minimal Gazebo (Ignition) launcher for the drone demos.

Starts `gz sim` with a world file located in this package's `simulation/`
directory and makes that directory discoverable via `IGN_GAZEBO_RESOURCE_PATH`.

Usage (once installed in a ROS 2 package):

    ros2 launch <your_pkg> gz_sim_drone.launch.py world:=warehouse.sdf
    ros2 launch <your_pkg> gz_sim_drone.launch.py world:=orchard.world
"""

import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, SetEnvironmentVariable
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


ARGUMENTS = [
    DeclareLaunchArgument(
        'world',
        default_value='warehouse.sdf',
        description='World file (e.g. warehouse.sdf, orchard.world) located in the simulation/ directory.',
    ),
]


def generate_launch_description():
    world = LaunchConfiguration('world')

    # Directory that contains this launch file; we treat it as the simulation
    # resources directory (contains worlds, models, etc.).
    sim_dir = os.path.dirname(__file__)

    # Append sim_dir to existing IGN_GAZEBO_RESOURCE_PATH so Gazebo can find
    # the worlds in this package.
    existing_path = os.environ.get('IGN_GAZEBO_RESOURCE_PATH', '')
    if existing_path:
        resource_path = sim_dir + ':' + existing_path
    else:
        resource_path = sim_dir

    set_resource_path = SetEnvironmentVariable(
        name='IGN_GAZEBO_RESOURCE_PATH',
        value=resource_path,
    )

    # Run `gz sim <world>`; the world file is resolved via IGN_GAZEBO_RESOURCE_PATH.
    gz_sim = Node(
        package='ros_gz_sim',
        executable='gz',
        name='gz_sim',
        output='screen',
        arguments=['sim', world],
    )

    ld = LaunchDescription(ARGUMENTS)
    ld.add_action(set_resource_path)
    ld.add_action(gz_sim)
    return ld



