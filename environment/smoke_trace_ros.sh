#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/jazzy/setup.bash
mkdir -p "$HOME/trace_ws/src" "$HOME/trace-smoke"
cd "$HOME/trace-smoke"
export ROS_DOMAIN_ID=87
export TURTLEBOT3_MODEL=burger
echo '=== versions ==='
printenv ROS_DISTRO
gz sim --versions
rosdep --version
colcon version-check 2>/dev/null || colcon --help | head -n 3
echo '=== packages ==='
for p in rviz2 ros_gz_bridge nav2_bringup slam_toolbox turtlebot3_gazebo; do ros2 pkg prefix "$p"; done
echo '=== GPU ==='
glxinfo -B
echo '=== DDS ==='
timeout -s INT 15 ros2 run demo_nodes_cpp talker > talker.log 2>&1 &
talker=$!
timeout -s INT 12 ros2 run demo_nodes_py listener > listener.log 2>&1 || true
wait "$talker" || true
grep -m 3 'I heard' listener.log
echo '=== RViz ==='
timeout -s INT 12 rviz2 > rviz.log 2>&1 || true
cat rviz.log
echo '=== TurtleBot3 launch parameters ==='
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py --show-args
echo '=== TurtleBot3 simulation ==='
timeout -s INT -k 10 65 ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py > turtlebot3.log 2>&1 &
sim=$!
sleep 22
ros2 topic list
timeout 15 ros2 topic echo /clock --once > clock.log 2>&1 || true
timeout 15 ros2 topic echo /scan --once > scan.log 2>&1 || true
wait "$sim" || true
head -n 8 clock.log
head -n 12 scan.log
tail -n 25 turtlebot3.log
