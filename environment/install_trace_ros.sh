#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
v=$(curl --fail --retry 3 -sSL https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest | python3 -c 'import sys,json; print(json.load(sys.stdin)["tag_name"])')
curl --fail --retry 3 -L -o /tmp/ros2-apt-source.deb "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${v}/ros2-apt-source_${v}.noble_all.deb"
dpkg -i /tmp/ros2-apt-source.deb
apt-get update
apt-get install -y ros-jazzy-desktop ros-jazzy-ros-gz ros-jazzy-navigation2 ros-jazzy-nav2-bringup ros-jazzy-slam-toolbox ros-jazzy-turtlebot3 ros-jazzy-turtlebot3-simulations python3-colcon-common-extensions python3-rosdep ros-dev-tools mesa-utils
