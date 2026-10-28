#!/usr/bin/env bash
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "$script_dir/.." && pwd)"
source /opt/ros/jazzy/setup.bash
source "$project_root/trace_dynamic_nav_ws/install/setup.bash"
export TURTLEBOT3_MODEL=burger
export ROS_DOMAIN_ID=91
ros2 launch --debug trace_dynamic_nav run_case.launch.py \
  case_id:=01_nominal_crossing result_dir:="$project_root/results/debug" gui:=false rviz:=false

