#!/usr/bin/env bash
source /opt/ros/jazzy/setup.bash
set -o pipefail
export TURTLEBOT3_MODEL=burger
export ROS_DOMAIN_ID=89
export GALLIUM_DRIVER=d3d12
export MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA

run_dir="/home/xxingxxing/trace-smoke-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$run_dir"
printf '%s\n' "$run_dir" > /home/xxingxxing/trace-smoke-latest-path.txt

cleanup() {
  for process_id in "${rviz_pid:-}" "${nav_pid:-}" "${slam_pid:-}" "${sim_pid:-}"; do
    if [ -n "$process_id" ] && kill -0 "$process_id" 2>/dev/null; then
      kill -INT "$process_id" 2>/dev/null || true
    fi
  done
  sleep 4
  pkill -INT -f '/opt/ros/jazzy/opt/gz_tools_vendor/bin/gz sim' 2>/dev/null || true
}
trap cleanup EXIT

echo '[OS]'
. /etc/os-release
echo "$PRETTY_NAME"
uname -r

echo '[PACKAGE AUDIT]'
audit_output="$(dpkg --audit)"
if [ -z "$audit_output" ]; then echo 'dpkg --audit: clean'; else echo "$audit_output"; fi

echo '[INSTALLED VERSIONS]'
dpkg-query -W -f='${Package}\t${Version}\t${db:Status-Abbrev}\n' \
  ros-jazzy-desktop ros-jazzy-rviz2 ros-jazzy-ros-gz \
  ros-jazzy-navigation2 ros-jazzy-nav2-bringup ros-jazzy-slam-toolbox \
  ros-jazzy-turtlebot3 ros-jazzy-turtlebot3-simulations \
  python3-colcon-core python3-colcon-common-extensions python3-rosdep

echo '[RUNTIME VERSIONS]'
echo "ROS_DISTRO=$ROS_DISTRO"
gz sim --versions
rosdep --version
colcon version-check 2>/dev/null | grep -E '^colcon-(core|cmake|ros|package-selection|parallel-executor) '

echo '[ROS PACKAGE PREFIXES]'
for ros_package in rviz2 ros_gz_bridge nav2_bringup slam_toolbox turtlebot3_gazebo; do
  printf '%s=' "$ros_package"
  ros2 pkg prefix "$ros_package"
done

echo '[GPU]'
nvidia-smi --query-gpu=name,driver_version --format=csv,noheader
glxinfo -B | grep -E 'Device:|Accelerated:|OpenGL renderer|OpenGL core profile version'

echo '[START GAZEBO + TURTLEBOT3]'
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py > "$run_dir/gazebo-turtlebot.log" 2>&1 &
sim_pid=$!
sleep 22

echo '[START SLAM TOOLBOX + NAV2 + RVIZ2]'
ros2 launch slam_toolbox online_async_launch.py use_sim_time:=true > "$run_dir/slam.log" 2>&1 &
slam_pid=$!
ros2 launch nav2_bringup navigation_launch.py use_sim_time:=true autostart:=true > "$run_dir/nav2.log" 2>&1 &
nav_pid=$!
rviz2 > "$run_dir/rviz.log" 2>&1 &
rviz_pid=$!
sleep 22

echo '[PROCESS CHECK]'
for process_id in "$sim_pid" "$slam_pid" "$nav_pid" "$rviz_pid"; do
  if kill -0 "$process_id" 2>/dev/null; then echo "PID $process_id running"; else echo "PID $process_id exited"; fi
done

echo '[TOPICS]'
ros2 topic list | tee "$run_dir/topics.txt"

echo '[CLOCK SAMPLE]'
timeout 12 ros2 topic echo /clock --once | tee "$run_dir/clock.txt"

echo '[LASER SAMPLE]'
timeout 12 ros2 topic echo /scan --once --field header | tee "$run_dir/scan-header.txt"

echo '[MAP SAMPLE]'
timeout 15 ros2 topic echo /map --once --field info | tee "$run_dir/map-info.txt"

echo '[LIFECYCLE STATES]'
for node_name in /slam_toolbox /bt_navigator /controller_server /planner_server; do
  printf '%s: ' "$node_name"
  ros2 lifecycle get "$node_name" || true
done

echo '[NAVIGATION ACTION SERVER]'
ros2 action list -t | grep navigate_to_pose || true

echo '[NAVIGATION GOAL TEST]'
timeout 40 ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
  "{pose: {header: {frame_id: map}, pose: {position: {x: 0.10, y: 0.0, z: 0.0}, orientation: {w: 1.0}}}}" \
  --feedback | tee "$run_dir/navigation-goal.txt"
nav_goal_status=${PIPESTATUS[0]}
echo "navigation_goal_exit=$nav_goal_status"

echo '[RVIZ LOG]'
grep -E 'OpenGl version|ERROR|FATAL' "$run_dir/rviz.log" | tail -n 20 || true

echo '[GAZEBO/TURTLEBOT RESULT]'
grep -E 'Entity creation successful|Creating .*Bridge|ERROR|FATAL' "$run_dir/gazebo-turtlebot.log" | tail -n 30 || true

echo '[SLAM RESULT]'
grep -E 'Registering sensor|ERROR|FATAL' "$run_dir/slam.log" | tail -n 20 || true

echo '[NAV2 RESULT]'
grep -E 'Managed nodes are active|ERROR|FATAL' "$run_dir/nav2.log" | tail -n 30 || true

echo '[LOG DIRECTORY]'
echo "$run_dir"
