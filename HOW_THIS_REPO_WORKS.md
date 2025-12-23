# How this repo works (beginner, objective, story format)

This repository is a **ROS 2 workspace** that lets you simulate a drone in **Gazebo (Ignition / Gazebo Sim)**, bridge the drone’s simulated sensors into **ROS 2 topics**, and then run **RTAB‑Map** to build a 3D map that you can view in **RViz**.

If you’ve never used ROS before, think of this repo as a “film set”:

- **Gazebo** is the *world* and the *actors* (the drone + its sensors).
- **ros_gz_bridge** is the *translator* between Gazebo’s message system and ROS 2’s message system.
- **RTAB‑Map** is the *cartographer* that listens to sensors and produces a map.
- **RViz** is the *viewer* where you see point clouds and the map.

The “story” below follows what actually happens when you run the commands in `terminalcommands.md`.

---

## The big picture (one diagram)

At runtime, the data flow looks like this:

```text
Gazebo world + drone model
  └── publishes sensor data in GZ Transport topics
        └── ros_gz_bridge parameter_bridge
              └── republishes as ROS 2 topics under /drone_1/...
                    ├── RTAB-Map (rgbd_sync, icp_odometry, rtabmap)
                    │     ├── publishes /drone_1/icp_odom (odometry)
                    │     ├── publishes /drone_1/cloud_map (map point cloud)
                    │     └── publishes TF transforms (map/odom frames)
                    └── RViz subscribes and visualizes (points + map)
```

Two concepts make this work:

- **Namespaces**: everything is grouped under `/drone_1/...` so you can run multiple drones later without topic collisions.
- **TF frames**: RTAB‑Map needs a consistent transform tree (frames like `base_link`, `lidar_link`, `odom`, `icp_odom`) to interpret sensor data in space.

---

## Chapter 1 — What kind of repo is this?

This is a **colcon workspace** (standard ROS 2 layout). In general:

- `src/` contains ROS 2 packages that **colcon builds**.
- `build/` and `install/` are **generated outputs** from `colcon build`.
- the top-level folders like `rviz/`, `simulation/`, `nav2/`, `rtabmap_husky/` are **local copies / configs / experiments**. Some are used directly, some are reference material.

### What is actually a ROS 2 package in *this* workspace?

In `src/` you have one package:

- `src/kdrone_gz/` → package name **`kdrone_gz`**
  - Purpose: “bring up Gazebo + spawn the drone + bridge sensors + publish static TFs”
  - Type: `ament_python` (Python package with launch files)

You can verify what ROS 2 can “see” after building + sourcing:

```bash
source /opt/ros/humble/setup.bash
source /home/oscar/px4_ros2_rviz/install/setup.bash
ros2 pkg list | grep kdrone_gz
```

---

## Chapter 2 — The three terminals (what each one does)

`terminalcommands.md` describes a 3‑terminal workflow:

1) **Simulation (Gazebo + drone + bridges)**: `kdrone_gz`
2) **SLAM (RTAB‑Map)**: RTAB‑Map nodes subscribe to the bridged sensors
3) **Visualization (RViz)**: shows point clouds and the generated map

The important thing to notice is: **Terminal 2 must run before Terminal 1/3 can do useful work**, because Terminal 2 is what *creates the drone and the sensor topics*.

---

## Chapter 3 — Terminal 2: “Create the world, spawn the drone, translate the sensors”

When you run:

```bash
ros2 launch kdrone_gz simulation.launch.py world:=warehouse.sdf namespace:=drone_1
```

ROS 2 finds the launch file because it is installed by the `kdrone_gz` package:

- Launch file: `src/kdrone_gz/launch/simulation.launch.py`
- Resources (world/model/bridge config): `src/kdrone_gz/simulation/*`

### What `kdrone_gz` actually launches

Conceptually, it starts four things:

- **Gazebo** (the simulator)
- **Model spawn** (create an entity called `iris_kdrone`)
- **Bridges**
  - `/clock` bridge (so ROS can run in “sim time”)
  - sensor bridges driven by a YAML config
- **Static TF publishers**
  - creates transforms like `base_link -> lidar_link` so RTAB‑Map can look up sensor poses

The sensor bridge config is:

- `src/kdrone_gz/simulation/drone_sensors_bridge.yaml`

That YAML is the “contract” between Gazebo and ROS 2. Example lines:

- **LiDAR points**: GZ → ROS
  - GZ topic `/drone_1/sensors/lidar_0/scan/points`
  - ROS topic `/drone_1/sensors/lidar3d_0/points`
- **Front RGB camera**: GZ → ROS
  - ROS topic `/drone_1/sensors/camera_0/color/image`
- **IMU**: GZ → ROS
  - ROS topic `/drone_1/imu`
- **Velocity command**: ROS → GZ
  - ROS topic `/drone_1/cmd_vel`
  - GZ topic `/model/iris_kdrone/cmd_vel`

This is why the rest of the system uses names like `sensors/lidar3d_0/points` and `sensors/camera_0/...`: the bridge **renames** Gazebo topics into a “Husky‑style” sensor naming convention so existing RTAB‑Map demos can be reused.

### Why `namespace:=drone_1` matters

ROS 2 namespaces are just prefixes. With `namespace:=drone_1`, you get:

- `/drone_1/sensors/...`
- `/drone_1/tf` and `/drone_1/tf_static` (when nodes are namespaced)
- `/drone_1/imu`, `/drone_1/cmd_vel`, ...

If you later spawn `namespace:=drone_2`, you can run a second copy in parallel.

---

## Chapter 4 — Terminal 1: “Make a map (RTAB‑Map)”

RTAB‑Map is not implemented in this repo; it is an **external ROS 2 package** (installed via apt or built from source). This repo’s job is to provide the simulated inputs (topics + TF) that RTAB‑Map expects.

### Important note about `rtabmap_husky/`

This repo includes a folder `rtabmap_husky/` containing launch files like `husky_slam3d_assemble.launch.py`.

However:

- `ros2 launch` (in ROS 2 Humble) runs launch files via **`ros2 launch <package_name> <launch_file_name>`**
- `rtabmap_husky/` in this repo is **not a ROS 2 package** (it has no `package.xml`), so ROS 2 will not “find” it as a package.

So, to run RTAB‑Map you generally have two options:

- **Option A (use upstream)**: run the launch files from the installed package `rtabmap_demos`
- **Option B (use the repo’s customized launch)**: turn `rtabmap_husky/` into a proper package under `src/` (so ROS 2 can launch it)

### What the customized launch is doing (the core idea)

The local file `rtabmap_husky/husky_slam3d_assemble.launch.py` is tuned for the drone:

- It runs `rtabmap_sync/rgbd_sync` to synchronize RGB + depth streams.
- It runs `rtabmap_odom/icp_odometry` on the 3D point cloud:
  - input: `/<robot_ns>/sensors/lidar3d_0/points`
  - output: odometry `/<robot_ns>/icp_odom`
- It runs `rtabmap_slam/rtabmap`:
  - input: RGB‑D + `scan_cloud`
  - output: map and a point cloud map (often published as `/<robot_ns>/cloud_map`)
- It runs `rtabmap_viz/rtabmap_viz` (RTAB‑Map’s GUI)

It also remaps topics so the nodes look inside the namespace:

- It remaps `rgb/image` → `sensors/camera_0/color/image`
- It remaps `depth/image` → `sensors/camera_0/depth/image`
- It remaps `scan_cloud` → `sensors/lidar3d_0/points`

And it sets the coordinate frames:

- Sensor frame is assumed to be `lidar_link`
- Odometry frame is assumed to be `icp_odom`

Those frame names must exist in TF. That is why `kdrone_gz` publishes static transforms like:

- `base_link -> lidar_link`
- `odom -> base_link` (static placeholder)
- `icp_odom -> odom` (static placeholder)

---

## Chapter 5 — Terminal 3: “See it in RViz”

The RViz config you use is:

- `rviz/drone_lidar_map.rviz`

It is set up to show:

- the raw point cloud: `/drone_1/sensors/lidar3d_0/points`
- the map cloud: `/drone_1/cloud_map`

It also sets RViz’s **Fixed Frame** to `icp_odom`.

That means:

- if TF does not contain a transform tree that lets RViz resolve `icp_odom -> <sensor frames>`, the displays will error
- if RTAB‑Map is not running (so `/drone_1/cloud_map` doesn’t exist), you’ll only see the raw cloud

The command in `terminalcommands.md` uses TF remaps so RViz listens to the namespaced TF topics:

```bash
ros2 run rviz2 rviz2 -d rviz/drone_lidar_map.rviz \
  --ros-args -p use_sim_time:=true \
  -r /tf:=/drone_1/tf -r /tf_static:=/drone_1/tf_static
```

That remapping is critical when TF is being published inside the namespace.

---

## Chapter 6 — “Sim time” (why everything uses `use_sim_time:=true`)

Gazebo publishes the simulation clock. ROS 2 nodes can either:

- use **wall time** (your computer’s clock), or
- use **sim time** (Gazebo’s `/clock`)

If one node uses wall time and another uses sim time, synchronization breaks (messages can look “from the future/past”), and tools like RViz/RTAB‑Map behave strangely.

So this repo consistently sets `use_sim_time:=true` and bridges `/clock`.

---

## What each top-level folder is for (quick tour)

- **`src/kdrone_gz/`**: the actual ROS 2 package you build
  - `launch/simulation.launch.py`: start Gazebo, spawn, bridge, TF
  - `simulation/*`: worlds, model SDF, bridge YAML, GUI config
  - `kdrone_gz/*.py`: example nodes (simple motion, simple CV)
- **`rviz/`**: RViz configs and a small helper launch file
- **`simulation/` (top-level)**: older / alternative launch + resources (not the same as `src/kdrone_gz/simulation/`)
- **`rtabmap_husky/`**: local copies of RTAB‑Map demo launch files (not a ROS package as-is)
- **`nav2/`** and **`maps/`**: navigation configs and example maps (mainly for the Husky-style demo flow)
- **`install_dependencies.sh` / `DEPENDENCIES.md`**: what to install
- **`build/`, `install/`, `log/`**: generated by colcon (outputs + logs)

---

## If you want a “checklist” for whether it’s working

After launching simulation (`kdrone_gz`):

- **Topics exist**:
  - `ros2 topic list | grep /drone_1/sensors`
  - `ros2 topic echo /clock --once`
- **LiDAR point cloud is non-empty**:
  - `ros2 topic hz /drone_1/sensors/lidar3d_0/points`

After launching RTAB‑Map:

- **Odometry exists**:
  - `ros2 topic echo /drone_1/icp_odom --once`
- **Map cloud exists**:
  - `ros2 topic hz /drone_1/cloud_map`

In RViz:

- Fixed Frame set to `icp_odom`
- Two point cloud displays show data

---

## What this repo does *not* do (important boundaries)

Objectively, this repo does **not** contain:

- PX4 flight control logic (PX4 SITL may be used in your environment, but it is not built here)
- a full drone controller / autonomy stack
- RTAB‑Map itself (it’s an external dependency)

What it *does* provide is the glue to make “simulated drone sensors” look like “ROS 2 robot sensors” so SLAM + visualization tools can run.


