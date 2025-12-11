"""
Top-level simulation launcher for the drone demo.

This replaces the Husky-specific Clearpath `simulation.launch.py` with a
simple composition of:

- `gz_sim_drone.launch.py` – runs Gazebo with a chosen world.
- `robot_spawn_drone.launch.py` – spawns the `iris_kdrone` model.

Usage (once installed in a ROS 2 package):

    ros2 launch <your_pkg> simulation.launch.py \
      world:=warehouse.sdf namespace:=drone_1
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, ThisLaunchFileDir


ARGUMENTS = [
    DeclareLaunchArgument(
        'world',
        default_value='warehouse.sdf',
        description='World file in simulation/ (e.g. warehouse.sdf, orchard.world).',
    ),
    DeclareLaunchArgument(
        'namespace',
        default_value='drone_1',
        description='ROS namespace for the drone.',
    ),
    DeclareLaunchArgument(
        'x',
        default_value='0.0',
        description='Initial X position.',
    ),
    DeclareLaunchArgument(
        'y',
        default_value='0.0',
        description='Initial Y position.',
    ),
    DeclareLaunchArgument(
        'z',
        default_value='1.0',
        description='Initial Z position.',
    ),
    DeclareLaunchArgument(
        'yaw',
        default_value='0.0',
        description='Initial yaw (in radians).',
    ),
]


def generate_launch_description():
    world = LaunchConfiguration('world')
    namespace = LaunchConfiguration('namespace')
    x = LaunchConfiguration('x')
    y = LaunchConfiguration('y')
    z = LaunchConfiguration('z')
    yaw = LaunchConfiguration('yaw')

    this_dir = ThisLaunchFileDir()

    gz_sim_launch = PathJoinSubstitution(
        [this_dir, 'gz_sim_drone.launch.py']
    )
    robot_spawn_launch = PathJoinSubstitution(
        [this_dir, 'robot_spawn_drone.launch.py']
    )
    sensors_bridge_launch = PathJoinSubstitution(
        [this_dir, 'drone_sensors_bridge.launch.py']
    )

    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(gz_sim_launch),
        launch_arguments=[('world', world)],
    )

    robot_spawn = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(robot_spawn_launch),
        launch_arguments=[
            ('namespace', namespace),
            ('x', x),
            ('y', y),
            ('z', z),
            ('yaw', yaw),
        ],
    )

    sensors_bridge = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(sensors_bridge_launch)
    )

    ld = LaunchDescription(ARGUMENTS)
    ld.add_action(gz_sim)
    ld.add_action(robot_spawn)
    ld.add_action(sensors_bridge)
    return ld
    return ld


