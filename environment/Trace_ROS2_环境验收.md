# Trace ROS 2 环境验收（2026-10-22）

目标发行版：WSL2 `Ubuntu-24.04`。本次仅检查和运行已安装软件，没有执行安装或升级；Ubuntu 26.04 未修改。

## 结论

### 安装并运行成功

| 组件 | 实际版本 | 本次运行结果 |
|---|---:|---|
| ROS 2 Desktop | Jazzy，元包 0.11.0 | 环境加载正常，包可发现 |
| Gazebo Harmonic | Gazebo Sim 8.15.0 | GUI/服务器启动，TurtleBot3 实体创建成功，仿真时钟运行 |
| RViz2 | 14.1.24 | 启动成功，OpenGL 4.6 |
| ros_gz | 1.0.24 | clock、joint_states、odom、tf、cmd_vel、imu、scan 桥接创建成功 |
| Nav2 / nav2_bringup | 1.3.13 | planner、controller、bt_navigator 均 active；导航目标成功 |
| SLAM Toolbox | 2.8.5 | active，注册激光传感器并发布地图 |
| TurtleBot3 | 2.3.6 | Burger 模型在 Gazebo 中生成成功 |
| TurtleBot3 simulations | 2.3.7 | `turtlebot3_world.launch.py` 启动成功 |
| colcon core | 0.21.3 | 示例包重新构建成功 |
| rosdep | 0.27.0 | 示例工作空间依赖检查通过 |

`dpkg --audit` 无异常。RTX 5060 通过 WSLg D3D12 硬件加速运行，OpenGL 渲染器不是 llvmpipe。

### 失败或异常

- 目标组件的安装检查、启动和导航测试没有失败项。
- 额外的 `ros2 doctor --report` 报告不完整：出现 `Fail to call PackageReport class functions` 和 `Fail to call RosdistroReport class functions`；随后 `ros2 doctor` 快速检查返回退出码 1，未给出组件故障详情。Gazebo、RViz2、ROS 图、SLAM、Nav2 和导航动作均通过独立运行测试，因此此项记录为诊断报告异常。
- `/clock` 高频话题采样时报告过丢失消息，但随后成功收到仿真时钟。它不影响本次功能验收。
- colcon 的 `version-check` 提示 `colcon-parallel-executor 0.4.0` 可用；当前 0.3.0 已正常完成构建。本次按要求未升级。

### 尚未测试

- 长时间稳定性、实时性能、CPU/GPU 压力和内存泄漏。
- 大范围路径规划、动态障碍避让、故障恢复和保存地图后的定位。
- 真实 TurtleBot3 硬件、串口/OpenCR、实体传感器和网络连接。
- 多机器人、多机 DDS、摄像头和其他未启用传感器。
- 完整 colcon lint 测试套件；此前 XML schema 下载超时，未将其计为通过。

## 关键命令输出

### 软件包与版本

```text
[OS]
Ubuntu 24.04.5 LTS
6.18.33.2-microsoft-standard-WSL2
[PACKAGE AUDIT]
dpkg --audit: clean

python3-colcon-common-extensions  0.3.0-100                 ii
python3-colcon-core               0.21.3+upstream-1         ii
python3-rosdep                    0.27.0-1                  ii
ros-jazzy-desktop                 0.11.0-1noble...          ii
ros-jazzy-nav2-bringup            1.3.13-1noble...          ii
ros-jazzy-navigation2             1.3.13-1noble...          ii
ros-jazzy-ros-gz                  1.0.24-1noble...          ii
ros-jazzy-rviz2                   14.1.24-1noble...         ii
ros-jazzy-slam-toolbox            2.8.5-1noble...           ii
ros-jazzy-turtlebot3              2.3.6-1noble...           ii
ros-jazzy-turtlebot3-simulations  2.3.7-1noble...           ii

ROS_DISTRO=jazzy
gz sim --versions: 8.15.0
rosdep --version: 0.27.0
```

### GPU 与图形

```text
NVIDIA GeForce RTX 5060 Laptop GPU, 592.27
Device: D3D12 (NVIDIA GeForce RTX 5060 Laptop GPU)
Accelerated: yes
OpenGL renderer string: D3D12 (NVIDIA GeForce RTX 5060 Laptop GPU)
OpenGL core profile version string: 4.6

[rviz2]: OpenGl version: 4.6 (GLSL 4.6)
```

### Gazebo、TurtleBot3 与 ros_gz

```text
[ros_gz_sim]: Entity creation successful.
[ros_gz_bridge]: Creating GZ->ROS Bridge: clock
[ros_gz_bridge]: Creating GZ->ROS Bridge: joint_states
[ros_gz_bridge]: Creating GZ->ROS Bridge: odom
[ros_gz_bridge]: Creating GZ->ROS Bridge: tf
[ros_gz_bridge]: Creating ROS->GZ Bridge: cmd_vel
[ros_gz_bridge]: Creating GZ->ROS Bridge: imu
[ros_gz_bridge]: Creating GZ->ROS Bridge: scan

/clock sample:
  sec: 41
  nanosec: 659000000

/scan header:
  stamp.sec: 44
  frame_id: base_scan
```

### SLAM 与 Nav2

```text
/slam_toolbox: active [3]
/bt_navigator: active [3]
/controller_server: active [3]
/planner_server: active [3]

/map info:
  resolution: 0.05000000074505806
  width: 80
  height: 102

/navigate_to_pose [nav2_msgs/action/NavigateToPose]
Goal accepted with ID: 79fad402833145cba4f75bb5c357373e
Result:
  error_code: 0
  error_msg: ''
Goal finished with status: SUCCEEDED
navigation_goal_exit=0
```

导航目标为地图坐标 `(x=0.10, y=0.0)`。目标被接受并成功完成，没有触发恢复行为。

### colcon 与 rosdep

```text
[ROSDEP CHECK]
All system dependencies have been satisfied

[COLCON BUILD]
Starting >>> trace_smoke_pkg
Finished <<< trace_smoke_pkg [0.25s]
Summary: 1 package finished [0.55s]
```

## 复查位置

- 本次完整运行日志：`/home/xxingxxing/trace-smoke-20261022-113526`
- 本次验收脚本：工作区中的 `verify_trace_ros.sh`
- 测试结束后已停止 Gazebo、RViz2、SLAM 和 Nav2；最终检查输出为 `no test processes`。
