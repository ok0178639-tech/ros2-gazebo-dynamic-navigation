#!/usr/bin/env bash
set -e
if ! grep -q '/opt/ros/jazzy/setup.bash' "$HOME/.bashrc"; then
  printf '\n# Trace ROS 2 Jazzy environment\nsource /opt/ros/jazzy/setup.bash\nexport TURTLEBOT3_MODEL=burger\n' >> "$HOME/.bashrc"
fi
mkdir -p "$HOME/trace_ws/src" "$HOME/trace-smoke"
source /opt/ros/jazzy/setup.bash
rosdep update --rosdistro jazzy > "$HOME/trace-smoke/rosdep-update.log" 2>&1
cd "$HOME/trace_ws/src"
if [ ! -d trace_smoke_pkg ]; then
 ros2 pkg create --build-type ament_cmake --license Apache-2.0 trace_smoke_pkg
fi
cd "$HOME/trace_ws"
colcon build --packages-select trace_smoke_pkg
rosdep check --from-paths src --ignore-src
