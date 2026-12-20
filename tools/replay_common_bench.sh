#!/usr/bin/env bash
# Rebuild the published benchmark reports from the saved replies.
# No network and no spend, so anyone can check the numbers.
set -euo pipefail
cd "$(dirname "$0")/.."
out="${1:-data}"
store="data/common_bench_calls.jsonl,data/common_bench_calls_gemma.jsonl,data/common_bench_calls_local.jsonl"
python3 -m pipeline.common_bench --provider replay --store "$store" \
  --n-reasoning 0 --n-structured 0 --n-injection 0 --n-needle 0 \
  --n-hard 120 --n-calibration 60 \
  --out "$out/common_bench_v2_hard_2026-12-20.json"
python3 -m pipeline.common_bench --provider replay --store "$store" \
  --n-calibration 0 --out "$out/common_bench_v2_easy_2026-12-20.json"
