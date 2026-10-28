#!/usr/bin/env bash
set -uo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "$script_dir/.." && pwd)"
batch_stamp="$(date +%Y%m%d-%H%M%S)"
batch_root="${TRACE_RESULTS_ROOT:-$project_root/results/final_batch_${batch_stamp}}"
mkdir -p "$batch_root"
export TRACE_RESULTS_ROOT="$batch_root"
cases=(
  01_nominal_crossing
  02_static_control
  03_slow_crossing
  04_fast_crossing
  05_delayed_entry
  06_long_occupancy
  07_reverse_phase
  08_offset_crossing
  09_return_trip
  10_diagonal_replan
)

failures=0
for case_id in "${cases[@]}"; do
  echo "===== $case_id ====="
  if ! bash "$script_dir/run_test.sh" "$case_id"; then
    failures=$((failures + 1))
  fi
done
echo "completed=${#cases[@]} failures=$failures"
python3 "$project_root/tools/summarize_results.py" --results-root "$batch_root"
echo "FINAL_BATCH_DIR=$batch_root"
exit "$failures"

