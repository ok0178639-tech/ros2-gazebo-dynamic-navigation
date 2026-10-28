#!/usr/bin/env bash
case_id="${1:-01_nominal_crossing}"
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "$script_dir/.." && pwd)"
workspace="$project_root/trace_dynamic_nav_ws"
run_stamp="$(date +%Y%m%d-%H%M%S)"
result_root="${TRACE_RESULTS_ROOT:-$project_root/results}"
result_dir="$result_root/${case_id}_${run_stamp}"
mkdir -p "$result_dir"

source /opt/ros/jazzy/setup.bash
source "$workspace/install/setup.bash"
set -euo pipefail
export TURTLEBOT3_MODEL=burger
export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-91}"
export GALLIUM_DRIVER=d3d12
export MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA

{
  . /etc/os-release
  echo "os=$PRETTY_NAME"
  echo "ros_distro=$ROS_DISTRO"
  echo "gazebo=$(gz sim --versions)"
  dpkg-query -W -f='${Package}=${Version}\n' \
    ros-jazzy-desktop ros-jazzy-rviz2 ros-jazzy-ros-gz \
    ros-jazzy-navigation2 ros-jazzy-nav2-bringup \
    ros-jazzy-turtlebot3 ros-jazzy-turtlebot3-simulations
} > "$result_dir/versions.txt"

cleanup() {
  if [[ -n "${launch_pid:-}" ]] && kill -0 "$launch_pid" 2>/dev/null; then
    kill -INT -- "-$launch_pid" 2>/dev/null || true
    sleep 5
    kill -TERM -- "-$launch_pid" 2>/dev/null || true
    sleep 2
    kill -KILL -- "-$launch_pid" 2>/dev/null || true
    wait "$launch_pid" 2>/dev/null || true
  fi
}
trap cleanup EXIT

setsid ros2 launch trace_dynamic_nav run_case.launch.py \
  case_id:="$case_id" result_dir:="$result_dir" \
  gui:="${TRACE_GUI:-false}" rviz:="${TRACE_RVIZ:-false}" \
  > "$result_dir/launch.log" 2>&1 &
launch_pid=$!

deadline=$((SECONDS + 190))
while (( SECONDS < deadline )); do
  if [[ -f "$result_dir/result.json" ]]; then
    sleep 3
    break
  fi
  if ! kill -0 "$launch_pid" 2>/dev/null; then
    break
  fi
  sleep 2
done

if [[ ! -f "$result_dir/result.json" ]]; then
  echo "No result.json produced; see $result_dir/launch.log" >&2
  exit 2
fi

cat "$result_dir/result.json"
python3 -c 'import json,sys; sys.exit(0 if json.load(open(sys.argv[1], encoding="utf-8"))["success"] else 1)' \
  "$result_dir/result.json"
echo "RESULT_DIR=$result_dir"

