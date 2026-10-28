#!/usr/bin/env bash
source /opt/ros/jazzy/setup.bash
export TURTLEBOT3_MODEL=burger ROS_DOMAIN_ID=88
export GALLIUM_DRIVER=d3d12 MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA
cd "$HOME/trace-smoke"
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py > gpu-sim.log 2>&1 &
sim=$!
trap 'kill -INT "$sim" "$slam" "$nav" "$rviz" 2>/dev/null; wait' EXIT
sleep 15
ros2 launch slam_toolbox online_async_launch.py use_sim_time:=true > slam.log 2>&1 &
slam=$!
ros2 launch nav2_bringup navigation_launch.py use_sim_time:=true autostart:=true > nav2.log 2>&1 &
nav=$!
rviz2 > gpu-rviz.log 2>&1 &
rviz=$!
sleep 18
timeout 12 ros2 topic echo /map --once --field info > map.log 2>&1
ros2 lifecycle get /slam_toolbox
ros2 lifecycle get /bt_navigator
ros2 lifecycle get /controller_server
cat map.log
cat gpu-rviz.log
echo '=== navigation errors ==='
grep -E 'ERROR|FATAL|Managed nodes are active' nav2.log | tail -n 8
echo '=== SLAM errors ==='
grep -E 'ERROR|FATAL|Registering' slam.log | tail -n 5
glxinfo -B | grep -E 'Device:|Accelerated:|OpenGL renderer'
exit 0
