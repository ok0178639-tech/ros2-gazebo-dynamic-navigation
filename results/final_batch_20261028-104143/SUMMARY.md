# Trace 动态导航测试汇总

> 本表来自冻结代码、同一配置和同一字段格式的连续 01--10 批次。中心距由两个异步 ROS 话题估算，
> 仅作诊断；“无接触”与“接触样本”来自 Gazebo Contact Sensor 的真实碰撞事件。

| 用例 | 总体 | Nav2 | 无接触 | 接触样本 | 导航(s) | 路径(m) | min scan(m) | 停止采样 | 终点误差(m) | 原始目录 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 01_nominal_crossing | SUCCEEDED | True | True | 0 | 37.784 | 7.7538 | 0.3398 | 0 | 0.2463 | `01_nominal_crossing_20261028-104143` |
| 02_static_control | SUCCEEDED | True | True | 0 | 41.853 | 7.7505 | 0.2311 | 35 | 0.2496 | `02_static_control_20261028-104253` |
| 03_slow_crossing | SUCCEEDED | True | True | 0 | 38.983 | 7.753 | 0.2628 | 0 | 0.2471 | `03_slow_crossing_20261028-104406` |
| 04_fast_crossing | SUCCEEDED | True | True | 0 | 38.983 | 7.7515 | 0.2621 | 0 | 0.2486 | `04_fast_crossing_20261028-104517` |
| 05_delayed_entry | SUCCEEDED | True | True | 0 | 39.063 | 7.7523 | 0.2526 | 0 | 0.2478 | `05_delayed_entry_20261028-104628` |
| 06_long_occupancy | SUCCEEDED | True | True | 0 | 39.453 | 7.751 | 0.2525 | 0 | 0.249 | `06_long_occupancy_20261028-104740` |
| 07_reverse_phase | SUCCEEDED | True | True | 0 | 39.063 | 7.7535 | 0.2627 | 0 | 0.2466 | `07_reverse_phase_20261028-104851` |
| 08_offset_crossing | SUCCEEDED | True | True | 0 | 38.983 | 7.752 | 0.2571 | 0 | 0.2481 | `08_offset_crossing_20261028-105002` |
| 09_return_trip | SUCCEEDED | True | True | 0 | 39.854 | 7.7743 | 0.2352 | 3 | 0.2489 | `09_return_trip_20261028-105113` |
| 10_diagonal_replan | SUCCEEDED | True | True | 0 | 42.724 | 8.8351 | 0.12 | 0 | 0.2423 | `10_diagonal_replan_20261028-105224` |
