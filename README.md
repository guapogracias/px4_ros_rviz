# Husky 3D LiDAR + RTAB-Map + Nav2 Starter

This folder contains **local copies** of all the key scripts and configs used in the Husky 3D LiDAR + camera + RTAB‑Map + Nav2 demo.  
You can use it as a reference or as a base to adapt for your own robot (e.g., a drone).

---

## 1. System Architecture (Big Picture)

From bottom to top:

- **Simulation (Gazebo / Ignition via `clearpath_gz`)**
  - Spawns a Husky A200 robot in the `warehouse` world.
  - Loads sensors based on `robot.yaml`:
    - RGB‑D camera (`camera_0`)
    - 2D LiDAR (`lidar2d_0`)
    - 3D LiDAR (`lidar3d_0`)
  - Publishes `/a200_0000/sensors/...` topics and `/clock` (sim time).

- **SLAM (RTAB‑Map)**
  - `icp_odometry`: LiDAR‑only odometry from `/sensors/lidar3d_0/points`.
  - `point_cloud_assembler`: accumulates deskewed 3D LiDAR into denser clouds.
  - `rgbd_sync`: synchronizes RGB‑D camera into `/rgbd_image`.
  - `rtabmap`: online SLAM using `icp_odom` + `rgbd_image` + assembled cloud.
  - `rtabmap_viz`: GUI for odometry + 3D map visualization.

- **Navigation (Nav2)**
  - `planner_server`: path planning on the RTAB‑Map / Nav2 map.
  - `controller_server`: local control and obstacle avoidance.
  - `bt_navigator`: behavior tree that drives the high‑level navigation logic.
  - `smoother_server`, `waypoint_follower`, `velocity_smoother`, costmaps, etc.

- **Visualization / Operator UI**
  - RViz with Nav2 layout (from `nav2.rviz`).
  - Tools: `2D Pose Estimate`, `Nav2 Goal`, map and robot visualization.

Key TF chain:

- `map → icp_odom → odom → base_link → {lidar3d_0_laser, camera_0_*_frame, ...}`

---

## 2. Files in This Starter Folder

- **`simulation/`**
  - `simulation.launch.py` – top‑level Husky sim launcher.
  - `robot_spawn.launch.py`, `gz_sim.launch.py` – included helpers.
  - `warehouse.sdf` – Gazebo world.
  - `gui.config` – Gazebo GUI configuration.

- **`clearpath_config/`**
  - `a200_sample.yaml` – sample Husky A200 with camera + 2D + 3D LiDAR (recommended).
  - `a200_velodyne.yaml` – sample A200 with 3D LiDAR only.
  - `robot.yaml` – your working config (if present when this folder was created).

- **`rtabmap_husky/`**
  - `husky_slam3d_assemble.launch.py` – **main 3D LiDAR + camera SLAM demo**.
  - `husky_slam3d.launch.py` – 3D LiDAR SLAM without cloud assembling.
  - `husky_slam2d.launch.py` – 2D LiDAR SLAM.
  - `husky_sim_scan*_demo.launch.py` – SLAM demos specifically for simulation.

- **`nav2/launch/`**
  - `nav2.launch.py` – Clearpath’s wrapper that configures Nav2 for Husky.
  - `navigation_launch.py` – upstream Nav2 bringup launch.

- **`nav2/config/`**
  - `nav2.yaml` – Husky A200 Nav2 configuration (planners, controllers, costmaps).
  - `slam.yaml`, `localization.yaml` – configs for SLAM / localization modes.

- **`maps/`**
  - `warehouse.yaml`, `warehouse.pgm` – example static map (used by some nav demos).

- **`rviz/`**
  - `view_navigation.launch.py` – RViz launcher for navigation view.
  - `nav2.rviz` – RViz configuration (fixed frame, displays, tools).

---

## 3. How to Run the Full Demo (Step‑By‑Step)

Assumption: ROS 2 Humble is installed and sourced (`source /opt/ros/humble/setup.bash`), and your `rtabmap_ros` workspace has been built and sourced in another terminal when needed.

### 3.1. Prepare Clearpath Husky Config

1. Ensure Clearpath config directory exists:
   ```bash
   mkdir -p ~/clearpath
   ```
2. Choose a config (copies from this starter folder):
   ```bash
   cp starter/clearpath_config/a200_sample.yaml ~/clearpath/robot.yaml
   ```
   - This gives you an A200 with camera + 2D + 3D LiDAR.

### 3.2. Terminal 1 – Start Simulation

```bash
source /opt/ros/humble/setup.bash
ros2 launch clearpath_gz simulation.launch.py
```

- When Gazebo opens, **click Play** as soon as possible so controllers don’t time‑out.

### 3.3. Terminal 2 – Start Husky SLAM (RTAB‑Map)

Source your workspace overlay (where you built `rtabmap_ros`):

```bash
source /opt/ros/humble/setup.bash
source ~/px4_ros2_ws/install/setup.bash   # adjust to your workspace

ros2 launch rtabmap_demos husky_slam3d_assemble.launch.py use_sim_time:=true
```

- This will:
  - Run ICP odometry (`icp_odometry`).
  - Assemble 3D LiDAR (`point_cloud_assembler`).
  - Run `rtabmap` and open `rtabmap_viz`.

### 3.4. Terminal 3 – Start Nav2 (Autonomous Navigation)

```bash
source /opt/ros/humble/setup.bash
ros2 launch clearpath_nav2_demos nav2.launch.py \
  setup_path:=$HOME/clearpath/ use_sim_time:=true
```

- Wait until the log shows that `controller_server`, `planner_server`, `bt_navigator`,
  and costmaps are **configured and activated** (no fatal errors).

### 3.5. Terminal 4 – Start RViz Navigation View

```bash
source /opt/ros/humble/setup.bash
ros2 launch clearpath_viz view_navigation.launch.py namespace:=a200_0000
```

In RViz:

1. Confirm **Fixed Frame** is `map`.
2. In the **Navigation 2** panel:
   - Ensure `Navigation` status becomes **active**.
3. Use the **Nav2 Goal** tool (top bar) to click‑drag a target pose on the map.
   - The Husky should start moving autonomously.

---

## 4. Useful Debug Commands

Check that key topics are publishing:

```bash
ros2 topic hz /a200_0000/sensors/lidar3d_0/points
ros2 topic hz /a200_0000/sensors/camera_0/color/image
ros2 topic hz /a200_0000/icp_odom
```

Check Nav2 lifecycle and actions:

```bash
ros2 lifecycle get /a200_0000/controller_server
ros2 lifecycle get /a200_0000/planner_server
ros2 lifecycle get /a200_0000/bt_navigator

ros2 action info /a200_0000/navigate_to_pose
```

Check that velocity commands are being produced:

```bash
ros2 topic echo /a200_0000/cmd_vel_nav
```

Generate TF tree (namespaced):

```bash
ros2 run tf2_tools view_frames \
  --ros-args -r tf:=/a200_0000/tf -r tf_static:=/a200_0000/tf_static
```

---

## 5. Adapting to Your Own Robot (e.g., Drone)

To port this architecture to a different robot:

- **Replace simulation**:
  - Use your own Gazebo world and URDF/description package instead of Husky’s.
- **Adapt `robot.yaml`‑equivalent**:
  - Define your robot’s sensors and TF tree (camera, LiDAR, IMU).
- **Copy and modify SLAM**:
  - Start from `starter/rtabmap_husky/husky_slam3d_assemble.launch.py`.
  - Change topics (`/sensors/...`) and frames (`frame_id`, `odom_frame_id`, etc.).
- **Copy and modify Nav2 configs**:
  - Start from `starter/nav2/config/nav2.yaml`.
  - Adjust robot footprint, velocity limits, and costmap sensor plugins.

Use this `starter` directory as your sandbox; you can freely edit these copies without touching the system‑installed packages.


# px4_ros_rviz
