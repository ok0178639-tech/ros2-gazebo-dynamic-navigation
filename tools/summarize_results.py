#!/usr/bin/env python3
"""Select the newest successful run for each case and build traceable summaries."""

import argparse
import csv
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CASE_IDS = [
    '01_nominal_crossing', '02_static_control', '03_slow_crossing',
    '04_fast_crossing', '05_delayed_entry', '06_long_occupancy',
    '07_reverse_phase', '08_offset_crossing', '09_return_trip',
    '10_diagonal_replan',
]


def final_goal_distance(data):
    if data.get('final_goal_distance_m') is not None:
        return data['final_goal_distance_m']
    final_xy = data.get('final_odom_world_xy')
    goal = data.get('goal')
    if final_xy and goal:
        return round(math.dist(final_xy, goal[:2]), 4)
    return None


def scan_review(min_scan):
    if min_scan is None:
        return 'NOT_AVAILABLE'
    if min_scan < 0.105:
        return 'POTENTIAL_CONTACT'
    if min_scan < 0.18:
        return 'MARGINAL_CLEARANCE_REVIEW'
    return 'CLEARANCE_GE_0.18M'


parser = argparse.ArgumentParser()
parser.add_argument('--results-root', type=Path, default=ROOT / 'results')
args = parser.parse_args()
RESULTS = args.results_root.resolve()
RESULTS.mkdir(parents=True, exist_ok=True)

rows = []
for case_id in CASE_IDS:
    candidates = sorted(RESULTS.glob(f'{case_id}_*'), reverse=True)
    selected = None
    for directory in candidates:
        result_file = directory / 'result.json'
        if not result_file.exists():
            continue
        data = json.loads(result_file.read_text(encoding='utf-8'))
        if data.get('success'):
            selected = (directory, data)
            break
    if selected is None:
        rows.append({
            'case_id': case_id,
            'overall_success': False,
            'navigation_success': False,
            'collision_free': None,
            'robot_contact_samples': None,
            'status': 'NO_SUCCESSFUL_RUN',
            'navigation_duration_sec': None,
            'path_length_m': None,
            'min_scan_m': None,
            'scan_clearance_review': 'NOT_AVAILABLE',
            'min_robot_obstacle_center_distance_m': None,
            'stop_samples': None,
            'final_goal_distance_m': None,
            'result_directory': None,
        })
        continue
    directory, data = selected
    min_scan = data.get('min_scan_m')
    rows.append({
        'case_id': case_id,
        'overall_success': bool(data.get('success')),
        'navigation_success': bool(data.get('navigation_success', data.get('success'))),
        'collision_free': data.get('collision_free'),
        'robot_contact_samples': data.get('robot_contact_samples'),
        'status': data.get('status'),
        'navigation_duration_sec': data.get('navigation_duration_sec'),
        'path_length_m': data.get('path_length_m'),
        'min_scan_m': min_scan,
        'scan_clearance_review': scan_review(min_scan),
        'min_robot_obstacle_center_distance_m': data.get('min_robot_obstacle_distance_m'),
        'stop_samples': data.get('stop_samples'),
        'final_goal_distance_m': final_goal_distance(data),
        'result_directory': directory.name,
    })

(RESULTS / 'summary.json').write_text(
    json.dumps({'selected_runs': rows}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

fieldnames = list(rows[0].keys())
with (RESULTS / 'summary.csv').open('w', newline='', encoding='utf-8-sig') as stream:
    writer = csv.DictWriter(stream, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

lines = [
    '# Trace 动态导航测试汇总', '',
    '> 每行选择该用例最新的 `success=true` 原始运行目录。中心距由两个异步 ROS 话题估算，',
    '> 仅作诊断；安全复核优先参考 LiDAR 最小量程与 `launch.log` 中 collision_monitor 事件。', '',
    '| 用例 | 总体 | Nav2 | 无接触 | 接触样本 | 导航(s) | 路径(m) | min scan(m) | 停止采样 | 终点误差(m) | 原始目录 |',
    '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|',
]
for row in rows:
    lines.append(
        f"| {row['case_id']} | {row['status']} | {row.get('navigation_success', '')} | "
        f"{row.get('collision_free', '')} | {row.get('robot_contact_samples', '')} | "
        f"{row.get('navigation_duration_sec', '')} | {row.get('path_length_m', '')} | "
        f"{row.get('min_scan_m', '')} | {row.get('stop_samples', '')} | "
        f"{row.get('final_goal_distance_m', '')} | `{row.get('result_directory', '')}` |")
(RESULTS / 'SUMMARY.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')

print(json.dumps(rows, ensure_ascii=False, indent=2))
