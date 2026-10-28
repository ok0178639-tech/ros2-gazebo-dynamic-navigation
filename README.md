# ros2_gazebo_dynamic_navigation_01

ROS 2 Jazzy + Gazebo Harmonic + Nav2 室内动态避障仿真工程。工程使用已安装的 TurtleBot3 Burger 差速机器人、360° LiDAR、Nav2 和确定性仿真定位，独立于现有 `trace_ws`。

定位以测试用例声明的精确初始位姿发布 `map → odom`，随后由 Gazebo 里程计连续更新机器人位姿。AMCL 保留运行并采集定位样本，但不广播 TF；这样可避免对称走廊中的错误重定位影响动态避障基准。

## 环境基线

- Ubuntu 24.04.5 LTS / WSL2
- ROS 2 Jazzy
- Gazebo Harmonic 8.15.0
- RViz2 14.1.24
- ros_gz 1.0.24
- Nav2 1.3.13
- SLAM Toolbox 2.8.5
- TurtleBot3 2.3.6，仿真包 2.3.7

## 目录

- `trace_dynamic_nav_ws/src/trace_dynamic_nav`：ROS 2 包
- `tools/generate_assets.py`：生成与 SDF 几何一致的静态地图和 Nav2 参数
- `scripts/build.sh`：生成资产并构建工作区
- `scripts/run_test.sh CASE_ID`：运行单个测试并采集日志
- `scripts/run_all.sh`：顺序运行 10 个测试
- `scripts/run_slam_smoke.sh`：独立启动 SLAM Toolbox、移动机器人并采集 `/map`
- `tools/summarize_results.py`：从原始 `result.json` 选择每组最新成功运行并生成汇总
- `results/`：真实仿真结果，每次运行使用独立目录

## 快速运行

Gazebo 的启动包装器不能可靠处理含英文撇号的 Windows 挂载路径，因此先部署到 Linux 原生目录；脚本检测到目标已存在时会拒绝覆盖：

```bash
bash scripts/deploy_wsl.sh
cd /home/xxingxxing/ros2_gazebo_dynamic_navigation_01
bash scripts/build.sh
bash scripts/run_test.sh 01_nominal_crossing
```

手动查看 GUI：

```bash
source trace_dynamic_nav_ws/install/setup.bash
ros2 launch trace_dynamic_nav run_case.launch.py \
  case_id:=01_nominal_crossing gui:=true rviz:=true \
  result_dir:=$PWD/results/manual
```

测试完成判据由两部分共同组成：`NavigateToPose` 动作必须成功，Gazebo Contact Sensor 必须全程未报告 TurtleBot3 与移动障碍物的真实接触。结果采集节点同时保存 JSON、CSV 轨迹样本和原始 launch 日志。机器人—移动障碍物中心距来自异步话题，只作诊断，不再作为碰撞判据。

冻结代码后的最终十组连续批次位于 `results/final_batch_20261028-104143/`，10/10 导航成功且 10/10 无接触。Contact Sensor 正对照位于 `results/contact_sensor_positive_control/`，预期并实际得到 `collision_free=false`。最终验收说明见 `FINAL_REPORT_2026-10-28.md`，GUI 证据见 `evidence/gui/`。

