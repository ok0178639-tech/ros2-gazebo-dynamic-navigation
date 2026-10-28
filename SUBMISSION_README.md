# 提交包说明

本提交包对应 Trace 正式任务 `ros2_gazebo_dynamic_navigation_01`。

优先阅读：

1. `FINAL_REPORT_2026-10-28.md`：最终结论、版本、十组结果、碰撞判据和证据索引；
2. `TEST_PLAN.md`：十组可复现用例与通过条件；
3. `results/final_batch_20261028-104143/SUMMARY.md`：最终同版本批次汇总；
4. `MANIFEST_SHA256.txt`：包内逐文件 SHA-256；
5. 压缩包同目录的 `ros2_gazebo_dynamic_navigation_01_submission_20261028_PACKAGE_SHA256.txt`：压缩包 SHA-256。

源码位于 `trace_dynamic_nav_ws/src/trace_dynamic_nav/`。构建、单例运行、十组运行、SLAM 冒烟和结果汇总脚本分别位于 `scripts/` 与 `tools/`。

包内不含 ROS 2 构建产物 `build/`、`install/`、`log/`，也不含 Python 缓存。
