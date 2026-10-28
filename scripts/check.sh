#!/usr/bin/env bash
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "$script_dir/.." && pwd)"
source /opt/ros/jazzy/setup.bash
source "$project_root/trace_dynamic_nav_ws/install/setup.bash"
set -euo pipefail

package_root="$project_root/trace_dynamic_nav_ws/src/trace_dynamic_nav"
python3 -m py_compile \
  "$package_root/trace_dynamic_nav/moving_obstacle.py" \
  "$package_root/trace_dynamic_nav/result_collector.py" \
  "$package_root/launch/run_case.launch.py" \
  "$package_root/launch/slam_smoke.launch.py"
ros2 pkg prefix trace_dynamic_nav
ros2 launch trace_dynamic_nav run_case.launch.py --show-args

