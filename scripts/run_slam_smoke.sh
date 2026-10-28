#!/usr/bin/env bash
set -eo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "$script_dir/.." && pwd)"
workspace="$project_root/trace_dynamic_nav_ws"
run_stamp="$(date +%Y%m%d-%H%M%S)"
result_dir="$project_root/results/slam_smoke_${run_stamp}"
mkdir -p "$result_dir"

source /opt/ros/jazzy/setup.bash
source "$workspace/install/setup.bash"
set -u
export TURTLEBOT3_MODEL=burger
export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-91}"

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

dpkg-query -W -f='${Package}=${Version}\n' ros-jazzy-slam-toolbox > "$result_dir/versions.txt"
setsid ros2 launch trace_dynamic_nav slam_smoke.launch.py > "$result_dir/launch.log" 2>&1 &
launch_pid=$!

active=false
for _ in $(seq 1 45); do
  if ros2 lifecycle get /slam_toolbox > "$result_dir/lifecycle.txt" 2>&1; then
    if grep -q 'active' "$result_dir/lifecycle.txt"; then
      active=true
      break
    fi
  fi
  sleep 1
done

if [[ "$active" != true ]]; then
  printf '{"success":false,"reason":"slam_toolbox_not_active"}\n' > "$result_dir/result.json"
  cat "$result_dir/result.json"
  exit 1
fi

ros2 topic info /scan -v > "$result_dir/scan_topic.txt"
ros2 topic pub --rate 10 --times 50 /cmd_vel geometry_msgs/msg/TwistStamped \
  "{twist: {linear: {x: 0.15}, angular: {z: 0.08}}}" > "$result_dir/motion.log" 2>&1
ros2 topic pub --once /cmd_vel geometry_msgs/msg/TwistStamped \
  "{twist: {linear: {x: 0.0}, angular: {z: 0.0}}}" >> "$result_dir/motion.log" 2>&1

map_received=false
if timeout 25 ros2 topic echo /map --once --field info > "$result_dir/map_info.txt" 2>&1; then
  map_received=true
fi
ros2 topic info /map -v > "$result_dir/map_topic.txt"
ros2 lifecycle get /slam_toolbox > "$result_dir/lifecycle_final.txt"

if [[ "$map_received" == true ]] && grep -q 'active' "$result_dir/lifecycle_final.txt"; then
  printf '{"success":true,"slam_toolbox_state":"active","map_received":true}\n' > "$result_dir/result.json"
else
  printf '{"success":false,"slam_toolbox_state":"unknown","map_received":false}\n' > "$result_dir/result.json"
fi

cat "$result_dir/result.json"
echo "RESULT_DIR=$result_dir"
[[ "$map_received" == true ]]
