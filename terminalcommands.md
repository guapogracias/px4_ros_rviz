Terminal 1 – RTAB‑Map:
     cd ~/px4_ros2_rviz     
     source /opt/ros/humble/setup.bash     
     source install/setup.bash     
     ros2 launch /home/oscar/px4_ros2_rviz/rtabmap_husky/husky_slam3d_assemble.launch.py use_sim_time:=true robot_ns:=drone_1

Terminal 2 – Gazebo + drone:
     cd ~/px4_ros2_rviz     
     source /opt/ros/humble/setup.bash     
     source install/setup.bash     
     ros2 launch kdrone_gz simulation.launch.py world:=warehouse.sdf namespace:=drone_1

Terminal 3 – RViz:
     cd ~/px4_ros2_rviz     
     source /opt/ros/humble/setup.bash     
     source install/setup.bash     
     ros2 run rviz2 rviz2 -d rviz/drone_lidar_map.rviz --ros-args -p use_sim_time:=true -r /tf:=/drone_1/tf -r /tf_static:=/drone_1/tf_static
