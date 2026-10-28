#!/usr/bin/env bash
set -uo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cases=(
  03_slow_crossing
  04_fast_crossing
  05_delayed_entry
  06_long_occupancy
  07_reverse_phase
  08_offset_crossing
  10_diagonal_replan
)

failures=0
for case_id in "${cases[@]}"; do
  echo "===== $case_id ====="
  if ! bash "$script_dir/run_test.sh" "$case_id"; then
    echo "CASE_FAILED=$case_id"
    failures=$((failures + 1))
  fi
done

echo "completed=${#cases[@]} failures=$failures"
exit "$failures"
