# ros2_gazebo_dynamic_navigation_01 最终报告

## 结论

冻结代码后的最终连续批次 `final_batch_20261028-104143` 已完成。10 组正式用例全部满足：

- `NavigateToPose` 返回 `SUCCEEDED`；
- `navigation_success=true`；
- `collision_free=true`；
- `robot_contact_samples=0`。

因此本批次结果为 10/10 导航成功、10/10 Gazebo Contact Sensor 无真实接触。所有数据均来自保存的 `result.json`、`samples.csv`、`launch.log` 和 `versions.txt`，没有人工补写测试数值。

## 实测环境

| 组件 | 实测版本 |
|---|---|
| Ubuntu | 24.04.5 LTS（WSL2） |
| ROS 2 | Jazzy；`ros-jazzy-desktop 0.11.0-1noble.20261006.040109` |
| Gazebo Harmonic | Gazebo Sim 8.15.0 |
| Nav2 | 1.3.13 |
| RViz2 | 14.1.24 |
| ros_gz | 1.0.24 |
| TurtleBot3 | 2.3.6；simulations 2.3.7 |

环境验收原件为 `Trace_ROS2_环境验收.md` 与 `verify_trace_ros.sh`。每个正式用例目录另保存了当次 `versions.txt`。

## 最终十组结果

| 用例 | 状态 | 导航(s) | 路径(m) | 最小 LiDAR(m) | 终点误差(m) | 接触样本 |
|---|---|---:|---:|---:|---:|---:|
| 01_nominal_crossing | SUCCEEDED | 37.784 | 7.7538 | 0.3398 | 0.2463 | 0 |
| 02_static_control | SUCCEEDED | 41.853 | 7.7505 | 0.2311 | 0.2496 | 0 |
| 03_slow_crossing | SUCCEEDED | 38.983 | 7.7530 | 0.2628 | 0.2471 | 0 |
| 04_fast_crossing | SUCCEEDED | 38.983 | 7.7515 | 0.2621 | 0.2486 | 0 |
| 05_delayed_entry | SUCCEEDED | 39.063 | 7.7523 | 0.2526 | 0.2478 | 0 |
| 06_long_occupancy | SUCCEEDED | 39.453 | 7.7510 | 0.2525 | 0.2490 | 0 |
| 07_reverse_phase | SUCCEEDED | 39.063 | 7.7535 | 0.2627 | 0.2466 | 0 |
| 08_offset_crossing | SUCCEEDED | 38.983 | 7.7520 | 0.2571 | 0.2481 | 0 |
| 09_return_trip | SUCCEEDED | 39.854 | 7.7743 | 0.2352 | 0.2489 | 0 |
| 10_diagonal_replan | SUCCEEDED | 42.724 | 8.8351 | 0.1200 | 0.2423 | 0 |

机器可读汇总为 `results/final_batch_20261028-104143/summary.json` 与 `summary.csv`，逐例原始日志保留在同目录下的十个用例目录中。

## 真实碰撞判据

Gazebo 世界启用了 Contact System，并在移动障碍物碰撞体上以 100 Hz 发布 `/moving_obstacle/contacts`。`ros_gz_bridge` 将其桥接为 `ros_gz_interfaces/msg/Contacts`，结果采集器只统计移动障碍物与 `burger` / `turtlebot` 碰撞体之间的事件。

正式用例的总体成功条件是：

```text
success = navigation_success AND collision_free
```

诊断用例 `99_contact_sensor_positive_control` 将移动障碍物置于机器人出生点，真实输出为：

- `navigation_success=true`；
- `collision_free=false`；
- `robot_contact_samples=2099`；
- `max_contact_depth_m=0.195948`；
- 检出底盘、左右轮、脚轮和 LiDAR 碰撞体接触对。

该正对照证明检测链路会在发生接触时失败，不是恒定输出“无碰撞”。

## 可视化与 SLAM 证据

- `evidence/gui/gazebo_dynamic_scene.png`：Gazebo 室内场景、狭窄通道、静态障碍、移动障碍和 TurtleBot3；
- `evidence/gui/rviz_navigation_lidar_path.png`：RViz2 地图、LiDAR、代价地图、机器人与规划路径；
- `evidence/gui/rviz_dynamic_avoidance.gif`：58 帧真实屏幕采集，覆盖机器人接近动态障碍、穿越通道并到达目标的过程；
- `results/slam_smoke_20261027-200013/`：SLAM Toolbox `/map` 发布、生命周期状态、LiDAR 话题、运动日志和结果 JSON。

## 复现

```bash
cd /home/xxingxxing/ros2_gazebo_dynamic_navigation_01
bash scripts/build.sh
bash scripts/run_all.sh
```

单例 GUI 复现：

```bash
source /opt/ros/jazzy/setup.bash
source trace_dynamic_nav_ws/install/setup.bash
ros2 launch trace_dynamic_nav run_case.launch.py \
  case_id:=10_diagonal_replan gui:=true rviz:=true \
  result_dir:=$PWD/results/manual_gui
```

## 提交说明

正式提交包不包含 `build/`、`install/`、`log/` 或 `__pycache__/`。包内提供文件清单、逐文件 SHA-256 和压缩包 SHA-256，可用于完整性检查。
