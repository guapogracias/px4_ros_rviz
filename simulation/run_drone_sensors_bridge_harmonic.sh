#!/usr/bin/env bash
set -euo pipefail

# Run the drone sensors bridge using a user-space ROS↔Gazebo Harmonic bridge overlay.
#
# Why this exists:
# - PX4 SITL (gz sim 8 / gz-msgs10) publishes Gazebo Transport messages as `gz.msgs.*`
# - Some ROS Humble `ros_gz_bridge` installs are linked against `libignition-msgs8`
#   and will not actually subscribe/convert `gz.msgs.*` topics (topics show up, but
#   no messages arrive on ROS).
# - The Harmonic bridge package links against `libgz-msgs10` and works.
#
# One-time, no-sudo setup (downloads + extracts .debs into your home dir):
#   mkdir -p ~/local/ros_gzharmonic_overlay && cd ~/local/ros_gzharmonic_overlay
#   apt-get download ros-humble-ros-gzharmonic-bridge ros-humble-ros-gzharmonic-interfaces
#   mkdir -p root && for deb in *.deb; do dpkg-deb -x "$deb" root; done
#
# Usage:
#   ./run_drone_sensors_bridge_harmonic.sh

WORKSPACE_ROOT="${WORKSPACE_ROOT:-$HOME/px4_ros2_rviz}"
GZH_PREFIX="${GZH_PREFIX:-$HOME/local/ros_gzharmonic_overlay/root/opt/ros/humble}"

if [[ ! -d "$GZH_PREFIX" ]]; then
  echo "ERROR: GZH_PREFIX not found: $GZH_PREFIX" >&2
  echo "Install the user-space overlay first (see header comments)." >&2
  exit 1
fi

source /opt/ros/humble/setup.bash

# Overlay the extracted gzharmonic packages.
export AMENT_PREFIX_PATH="$GZH_PREFIX:${AMENT_PREFIX_PATH:-}"
export CMAKE_PREFIX_PATH="$GZH_PREFIX:${CMAKE_PREFIX_PATH:-}"
export LD_LIBRARY_PATH="$GZH_PREFIX/lib:${LD_LIBRARY_PATH:-}"
export PATH="$GZH_PREFIX/lib/ros_gz_bridge:${PATH}"
export PYTHONPATH="$GZH_PREFIX/local/lib/python3.10/dist-packages:${PYTHONPATH:-}"

# Ensure the bridge uses local GZ transport (most reliable on laptops / single-machine SITL).
export GZ_IP="${GZ_IP:-127.0.0.1}"

# Your workspace (so the launch file + YAML are found as expected).
if [[ -f "$WORKSPACE_ROOT/install/setup.bash" ]]; then
  source "$WORKSPACE_ROOT/install/setup.bash"
fi

exec ros2 launch "$WORKSPACE_ROOT/simulation/drone_sensors_bridge.launch.py"





