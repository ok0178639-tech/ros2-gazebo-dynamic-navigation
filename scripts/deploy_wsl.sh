#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "$script_dir/.." && pwd)"
target="/home/xxingxxing/ros2_gazebo_dynamic_navigation_01"

if [[ -e "$target" ]]; then
  echo "Refusing to overwrite existing runtime directory: $target" >&2
  exit 3
fi

mkdir -p "$target/trace_dynamic_nav_ws"
cp -a "$project_root/README.md" "$project_root/TEST_PLAN.md" "$target/"
cp -a "$project_root/scripts" "$project_root/tools" "$target/"
cp -a "$project_root/trace_dynamic_nav_ws/src" "$target/trace_dynamic_nav_ws/"
mkdir -p "$target/results"
echo "$target"

