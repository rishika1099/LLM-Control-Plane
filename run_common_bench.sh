#!/usr/bin/env bash
# Hosted-track common benchmark on Vertex AI (HPML credit).
# Project self-improving-ai-513000 already has Vertex enabled.
# Estimated hosted cost ~$1.64 at list prices; hard cap $5 in the harness.
set -euo pipefail
cd "$(dirname "$0")"

export GOOGLE_CLOUD_PROJECT="${GOOGLE_CLOUD_PROJECT:-self-improving-ai-513000}"

command -v gcloud >/dev/null || { echo "gcloud not found; install Google Cloud SDK first"; exit 1; }
gcloud auth list --filter=status:ACTIVE --format="value(account)" | grep -q . \
  || { echo "no active gcloud account; run: gcloud auth login"; exit 1; }
# ADC + quota project so calls bill to the credit project
gcloud auth application-default print-access-token >/dev/null 2>&1 \
  || gcloud auth application-default login
gcloud auth application-default set-quota-project "$GOOGLE_CLOUD_PROJECT"

echo "Project: $GOOGLE_CLOUD_PROJECT"
echo "Note: Claude partner models must be enabled once in Vertex AI Model Garden."
python3 -m pipeline.common_bench --provider vertex --track hosted \
  --project "$GOOGLE_CLOUD_PROJECT" --max-cost-usd 5 --yes-spend \
  --out "reports/common_bench_vertex_$(date +%Y%m%d).json"
