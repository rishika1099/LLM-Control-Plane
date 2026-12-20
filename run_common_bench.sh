#!/usr/bin/env bash
# Hosted models on Vertex AI, billed to the project's credit.
#
#   ./run_common_bench.sh               # print the estimate, spend nothing
#   ./run_common_bench.sh --yes-spend   # run for real
#
# Saved replies are reused, so models that already finished cost nothing.
# MAX_COST_USD is a hard stop on the list-price total of every call in STORE.
set -euo pipefail
cd "$(dirname "$0")"

export GOOGLE_CLOUD_PROJECT="${GOOGLE_CLOUD_PROJECT:-self-improving-ai-513000}"
STORE="${STORE:-data/common_bench_calls.jsonl}"
MAX_COST_USD="${MAX_COST_USD:-25}"
DAY="$(date +%Y-%m-%d)"

if [ "${1:-}" = "--yes-spend" ]; then
  provider=(--provider vertex --yes-spend)
  OUT=reports
  command -v gcloud >/dev/null || { echo "gcloud not found; install Google Cloud SDK first"; exit 1; }
  gcloud auth application-default print-access-token >/dev/null 2>&1 \
    || { echo "not signed in; run: gcloud auth application-default login"; exit 1; }
else
  provider=(--provider mock)
  OUT="$(mktemp -d)"   # made-up results never land in reports/
  echo "Estimate only, using made-up replies. Add --yes-spend to run for real."
fi

common=("${provider[@]}" --track hosted --project "$GOOGLE_CLOUD_PROJECT"
        --store "$STORE" --max-cost-usd "$MAX_COST_USD" --concurrency 8)
# Two runs, because the suites share one random seed: asking for both at
# once would change the hard questions.
python3 -m pipeline.common_bench "${common[@]}" \
  --n-reasoning 0 --n-structured 0 --n-injection 0 --n-needle 0 \
  --n-hard 120 --n-calibration 60 --out "$OUT/common_bench_hard_$DAY.json"
python3 -m pipeline.common_bench "${common[@]}" \
  --n-calibration 0 --out "$OUT/common_bench_easy_$DAY.json"
