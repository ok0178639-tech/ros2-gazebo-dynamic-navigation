#!/usr/bin/env bash
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "$script_dir/.." && pwd)"
source /opt/ros/jazzy/setup.bash
set -euo pipefail
export TURTLEBOT3_MODEL=burger

python3 "$project_root/tools/generate_assets.py"
cd "$project_root/trace_dynamic_nav_ws"
rosdep check --from-paths src --ignore-src --skip-keys ament_python
colcon build --symlink-install

