"""
Drone simulation launcher (kdrone_gz).

This is Option 1: a new package `kdrone_gz` that plays the role of
`clearpath_gz` but spawns the iris_kdrone drone model instead of Husky.

Once this package is built in a ROS 2 workspace, you can run:

    ros2 launch kdrone_gz simulation.launch.py \
      world:=warehouse.sdf namespace:=drone_1
"""

import os

from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    SetEnvironmentVariable,
    IncludeLaunchDescription,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node


def generate_launch_description():
    world = LaunchConfiguration('world')
    namespace = LaunchConfiguration('namespace')
    x = LaunchConfiguration('x')
    y = LaunchConfiguration('y')
    z = LaunchConfiguration('z')
    yaw = LaunchConfiguration('yaw')

    arguments = [
        DeclareLaunchArgument(
            'world',
            default_value='warehouse.sdf',
            description='World file in kdrone_gz/simulation (e.g. warehouse.sdf, orchard.world).',
        ),
        DeclareLaunchArgument(
            'namespace',
            default_value='drone_1',
            description='ROS namespace for the drone.',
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

    pkg_share = get_package_share_directory('kdrone_gz')
    sim_dir = os.path.join(pkg_share, 'simulation')
    model_path = os.path.join(sim_dir, 'iris_kdrone', 'model.sdf')
    gui_config = os.path.join(sim_dir, 'gui.config')
    bridge_config = os.path.join(sim_dir, 'drone_sensors_bridge.yaml')

    # ros_gz_sim's own gz_sim.launch.py handles calling the right `gz` command
    # for the installed Gazebo version. We just pass it the world and GUI
    # config as arguments.
    pkg_ros_gz_sim = get_package_share_directory('ros_gz_sim')
    gz_sim_launch = PathJoinSubstitution(
        [pkg_ros_gz_sim, 'launch', 'gz_sim.launch.py']
    )

    # Make sure Gazebo can find the worlds and models in this package.
    existing_path = os.environ.get('IGN_GAZEBO_RESOURCE_PATH', '')
    if existing_path:
        resource_path = sim_dir + ':' + existing_path
    else:
        resource_path = sim_dir

    set_resource_path = SetEnvironmentVariable(
        name='IGN_GAZEBO_RESOURCE_PATH',
        value=resource_path,
    )

    # Gazebo (Ignition) simulator via ros_gz_sim's helper launch.
    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([gz_sim_launch]),
        launch_arguments=[
            (
                'gz_args',
                [world, ' -v 4 --gui-config ', gui_config],
            )
        ],
    )

    # Spawn the iris_kdrone model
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

    # Optional: clock bridge so ROS 2 /clock is driven by simulation time.
    clock_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='clock_bridge',
        output='screen',
        arguments=['/clock@rosgraph_msgs/msg/Clock[ignition.msgs.Clock'],
    )

    # Bridge drone sensors from GZ topics to ROS topics.
    sensors_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='drone_sensors_bridge',
        output='screen',
        parameters=[
            {
                'use_sim_time': True,
                'config_file': bridge_config,
            }
        ],
    )

    # Static TFs for the drone sensors in the robot namespace.
    # These provide base_link -> {lidar_link, camera_*_link, imu_link}
    # so that icp_odometry and RTAB-Map can look up transforms.
    tf_lidar = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='lidar_tf',
        namespace=namespace,
        arguments=['0.15', '0', '0', '0', '0', '0', 'base_link', 'lidar_link'],
        remappings=[('/tf_static', 'tf_static')],
        output='screen',
    )

    tf_camera_front = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='camera_front_tf',
        namespace=namespace,
        arguments=['0.2', '0', '0', '0', '0', '0', 'base_link', 'camera_front_link'],
        remappings=[('/tf_static', 'tf_static')],
        output='screen',
    )

    # Optical frame for front camera (needed by RTAB-Map RGBD conversion)
    tf_camera_front_optical = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='camera_front_optical_tf',
        namespace=namespace,
        # Simple identity for now: camera_front_link -> camera_front_optical_frame
        arguments=['0', '0', '0', '0', '0', '0', 'camera_front_link', 'camera_front_optical_frame'],
        remappings=[('/tf_static', 'tf_static')],
        output='screen',
    )

    tf_camera_down = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='camera_down_tf',
        namespace=namespace,
        arguments=['0', '0', '-0.05', '0', '1.5708', '0', 'base_link', 'camera_down_link'],
        remappings=[('/tf_static', 'tf_static')],
        output='screen',
    )

    # Optical frame for downward camera (for completeness)
    tf_camera_down_optical = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='camera_down_optical_tf',
        namespace=namespace,
        arguments=['0', '0', '0', '0', '0', '0', 'camera_down_link', 'camera_down_optical_frame'],
        remappings=[('/tf_static', 'tf_static')],
        output='screen',
    )

    tf_imu = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='imu_tf',
        namespace=namespace,
        arguments=['0', '0', '0', '0', '0', '0', 'base_link', 'imu_link'],
        remappings=[('/tf_static', 'tf_static')],
        output='screen',
    )

    # Static TF for odom -> base_link in the robot namespace.
    # This provides the odometry frame expected by icp_odometry / RTAB-Map.
    tf_odom_base = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='odom_base_link_tf',
        namespace=namespace,
        arguments=['0', '0', '0', '0', '0', '0', 'odom', 'base_link'],
        remappings=[('/tf_static', 'tf_static')],
        output='screen',
    )

    # Provide a TF frame for icp_odom, used by RTAB-Map as fixed odom frame.
    # Here we simply make icp_odom coincide with odom (identity transform).
    tf_icp_odom = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='icp_odom_tf',
        namespace=namespace,
        arguments=['0', '0', '0', '0', '0', '0', 'icp_odom', 'odom'],
        remappings=[('/tf_static', 'tf_static')],
        output='screen',
    )

    ld = LaunchDescription(arguments)
    ld.add_action(set_resource_path)
    ld.add_action(gz_sim)
    ld.add_action(spawn_drone)
    ld.add_action(clock_bridge)
    ld.add_action(sensors_bridge)
    ld.add_action(tf_lidar)
    ld.add_action(tf_camera_front)
    ld.add_action(tf_camera_front_optical)
    ld.add_action(tf_camera_down)
    ld.add_action(tf_camera_down_optical)
    ld.add_action(tf_imu)
    ld.add_action(tf_odom_base)
    ld.add_action(tf_icp_odom)
    return ld


