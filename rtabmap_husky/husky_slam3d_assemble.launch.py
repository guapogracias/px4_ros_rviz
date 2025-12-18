#
#
# Example with gazebo:
#   1) Launch simulator (husky):
#     $ ros2 launch clearpath_gz simulation.launch.py
#     Click on "Play" button on bottom-left of gazebo as soon as you can see it to avoid controllers crashing after 5 sec.
#
#   2) Launch rviz:
#     $ ros2 launch clearpath_viz view_navigation.launch.py namespace:=a200_0000
#
#   3) Launch SLAM:
#     $ ros2 launch rtabmap_demos husky_slam3d_assemble.launch.py use_sim_time:=true
#
#   4) Launch nav2"
#     $ ros2 launch clearpath_nav2_demos nav2.launch.py setup_path:=$HOME/clearpath/ use_sim_time:=true
#
#   4) Click on "Play" button on bottom-left of gazebo.
#
#   5) Move the robot:
#     b) By sending goals with RVIZ's "Nav2 Goal" button in action bar.
#     a) By teleoperating:
#        $ ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -r cmd_vel:=/a200_0000/cmd_vel
#

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch.conditions import UnlessCondition


def generate_launch_description():

    use_sim_time = LaunchConfiguration('use_sim_time')
    robot_ns = LaunchConfiguration('robot_ns')
    use_px4_odom = LaunchConfiguration('use_px4_odom')

    icp_odom_parameters={
          'odom_frame_id':'icp_odom',
          # Use TF odom -> base_link as an initial guess to help ICP converge.
          'guess_frame_id':'odom',
          'OdomF2M/ScanSubtractRadius': '0.3',  # match voxel size
          'OdomF2M/ScanMaxSize': '15000'
    }

    rtabmap_parameters={
          # Use front RGB-D camera (for color/visuals) and 3D lidar scan_cloud.
          # Mapping still relies on external odometry (icp_odom).
          'subscribe_rgbd':True,
          'subscribe_depth':False,
          'subscribe_rgb':False,
          'subscribe_scan_cloud':True,
          'use_action_for_goal':True,
          # Let RTAB-Map read odom from the /drone_1/icp_odom topic directly,
          # instead of requiring odom to be synchronized inside rgbd_sync.
          'odom_sensor_sync': False,
          'topic_queue_size': 30,
          'sync_queue_size': 30,
          'approx_sync': True,
          'qos': 1,
          # RTAB-Map's parameters should be strings:
          'Mem/NotLinkedNodesKept':'false',
          'Grid/RangeMin':'0.5',              # ignore laser scan points on the robot itself
          'Grid/NormalsSegmentation':'false', # Use passthrough filter to detect obstacles
          'Grid/MaxGroundHeight':'0.20',      # ground band thicker for flying robot
          'Grid/MaxObstacleHeight':'5',       # accept tall shelves / drone altitude
          'Grid/RayTracing':'true',           # Fill empty space
          'Grid/3D':'true',                   # Use full 3D occupancy grid
          # Extend RTAB-Map's grid range so we keep lidar returns farther out.
          'Grid/RangeMax': '20',
          'RGBD/OptimizeMaxError':'0.3',      # keep Husky's stricter loop closure filter
          'Rtabmap/DetectionRate': '0'        # Rate is limited by the assembling time below (1 Hz)
    }

    # Shared parameters between different nodes
    shared_parameters={
          'frame_id':'lidar_link',
          'use_sim_time':use_sim_time,
          # RTAB-Map's parameters should be strings:
          'Reg/Strategy':'1',
          # For the flying drone, allow full 6DoF motion instead of forcing planar motion.
          'Reg/Force3DoF':'false',
          'Mem/NotLinkedNodesKept':'false',
          # Use a slightly finer voxel size to give ICP more structure.
          'Icp/VoxelSize': '0.25',
          # Looser correspondence distance for 3D lidar in cluttered scenes.
          'Icp/MaxCorrespondenceDistance': '5',
          'Icp/PointToPlaneGroundNormalsUp': '0.9',
          'Icp/RangeMin': '0.5',
          # Allow ICP to match points farther away (consistent with Grid/RangeMax).
          'Icp/RangeMax': '20',
          # Limit per-step translation so large jumps are rejected.
          'Icp/MaxTranslation': '1.5'
    }

    remappings=[
          ('/tf', 'tf'),
          ('/tf_static', 'tf_static'),
          ('odom', 'icp_odom'),
          ('rgb/image', 'sensors/camera_0/color/image'),
          ('rgb/camera_info', 'sensors/camera_0/color/camera_info'),
          ('depth/image', 'sensors/camera_0/depth/image')]

    return LaunchDescription([

        # Launch arguments
        DeclareLaunchArgument(
            'use_sim_time', default_value='false', choices=['true', 'false'],
            description='Use simulation (Gazebo) clock if true'),
        
        DeclareLaunchArgument(
            'robot_ns', default_value='a200_0000',
            description='Robot namespace.'),

        DeclareLaunchArgument(
            'use_px4_odom',
            default_value='false',
            choices=['true', 'false'],
            description=(
                'If true, assume external odometry (e.g., PX4) publishes '
                '/<robot_ns>/icp_odom and do not launch icp_odometry here.'
            ),
        ),

        # Nodes to launch
        Node(
            package='rtabmap_sync', executable='rgbd_sync', output='screen',
            namespace=robot_ns,
            parameters=[{'approx_sync':False, 'use_sim_time':use_sim_time}],
            remappings=remappings),

        Node(
            package='rtabmap_odom', executable='icp_odometry', output='screen',
            namespace=robot_ns,
            parameters=[icp_odom_parameters, shared_parameters],
            remappings=remappings + [('scan_cloud', 'sensors/lidar3d_0/points')],
            # Use 'info' so we actually see why odom updates may be rejected
            arguments=["--ros-args", "--log-level", 'info'],
            # Skip this node when using PX4 (or any external) odometry on /<ns>/icp_odom.
            condition=UnlessCondition(use_px4_odom),
        ),

        # SLAM Mode: feed raw 3D lidar directly to RTAB-Map. This avoids the
        # point_cloud_assembler constantly resetting the cloud when odometry
        # updates are weak/null, which was keeping the 3D map empty.
        Node(
            package='rtabmap_slam', executable='rtabmap', output='screen',
            namespace=robot_ns,
            parameters=[rtabmap_parameters, shared_parameters],
            remappings=remappings + [('scan_cloud', 'sensors/lidar3d_0/points')],
            arguments=['-d']),

        Node(
            package='rtabmap_viz', executable='rtabmap_viz', output='screen',
            namespace=robot_ns,
            parameters=[rtabmap_parameters, shared_parameters,
                        {"odometry_node_name": "icp_odometry"}],
            remappings=remappings + [('scan_cloud', 'sensors/lidar3d_0/points')]),
    ])
