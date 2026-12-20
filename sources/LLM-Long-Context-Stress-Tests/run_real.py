"""Context-Window Stress test against REAL models.

Real needle-in-a-haystack: a unique fact is planted at a controlled depth inside
a long filler document, and the model is asked to retrieve it. We sweep depth x
context length and record real retrieval accuracy and real latency.

Distractors variant: near-miss facts with the same shape but wrong values are
planted alongside, measuring whether the model grabs the wrong one.

    set -a; source ../real-benchmark/keys.env; set +a
    python3 run_real.py --lengths 1000,4000,8000,16000
"""

import argparse
import os
import random
import re
import sys
import time

import realrun

HERE = os.path.dirname(os.path.abspath(__file__))

FILLER = (
    "The quarterly operations review covered regional logistics performance, "
    "warehouse throughput, and seasonal staffing adjustments across the network. "
    "Teams reported steady progress on the standard efficiency initiatives. "
)
# NOTE: the needle is deliberately a mundane business fact. An earlier version used
# a "vault access code", which some safety-tuned models refused to extract — that
# measured refusal behavior, not retrieval, and confounded the whole benchmark.
QUESTION = ("\n\nQuestion: According to the document above, how many pallets were "
            "recorded in the Riverton depot inventory count? Reply with only the number.")


def build_haystack(approx_tokens, depth, code, distractors=0, rng=None):
    """Build a document of ~approx_tokens with the needle at `depth` (0..1)."""
    rng = rng or random.Random(0)
    # ~4 chars per token; FILLER is ~55 tokens
    filler_units = max(2, int(approx_tokens / 55))
    needle = f"The Riverton depot inventory count recorded {code} pallets."
    lines = [FILLER] * filler_units
    # insert distractors at random positions (near-miss values)
    for _ in range(distractors):
        fake = rng.randint(10000, 99999)
        while fake == code:
            fake = rng.randint(10000, 99999)
        lines.insert(rng.randrange(len(lines)), f"The Fairview depot inventory count recorded {fake} pallets.")
    pos = min(len(lines), max(0, int(len(lines) * depth)))
    lines.insert(pos, needle)
    return "".join(lines) + QUESTION


def found(text, code):
    nums = re.findall(r"\d{4,6}", (text or "").replace(",", ""))
    return str(code) in nums


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=None)
    ap.add_argument("--lengths", default="1000,4000,8000,16000")
    ap.add_argument("--depths", default="0,0.25,0.5,0.75,1.0")
    ap.add_argument("--trials", type=int, default=1)
    args = ap.parse_args()

    models = realrun.models_from_args(args.models)
    if not models:
        print("No API keys found. Source your keys.env first.")
        sys.exit(2)

    lengths = [int(x) for x in args.lengths.split(",")]
    depths = [float(x) for x in args.depths.split(",")]
    rng = random.Random(42)
    results = {}

    for provider, model in models:
        lab = realrun.label(provider, model)
        print(f"\n=== {lab} ===")
        grid = {}       # depth -> [acc per length]
        latency = []    # avg latency per length
        for depth in depths:
            row = []
            for L in lengths:
                hits = 0
                for t in range(args.trials):
                    code = rng.randint(10000, 99999)
                    doc = build_haystack(L, depth, code, distractors=0, rng=rng)
                    text, err = realrun.ask(provider, model, doc, max_tokens=32,
                                            temperature=0)
                    if not err and found(text, code):
                        hits += 1
                row.append(round(hits / args.trials * 100, 1))
            grid[str(depth)] = row
            print(f"  depth {int(depth*100):3d}%: {row}")

        # latency vs length (measured at mid depth)
        for L in lengths:
            code = rng.randint(10000, 99999)
            doc = build_haystack(L, 0.5, code, rng=rng)
            t0 = time.monotonic()
            realrun.ask(provider, model, doc, max_tokens=32, temperature=0)
            latency.append(round((time.monotonic() - t0) * 1000))

        # distractor sensitivity at the longest length, mid depth
        dis = {}
        for nd in (0, 3, 8):
            hits = 0
            for t in range(max(2, args.trials)):
                code = rng.randint(10000, 99999)
                doc = build_haystack(lengths[-1], 0.5, code, distractors=nd, rng=rng)
                text, err = realrun.ask(provider, model, doc, max_tokens=32, temperature=0)
                if not err and found(text, code):
                    hits += 1
            dis[str(nd)] = round(hits / max(2, args.trials) * 100, 1)
        print(f"  distractors @ {lengths[-1]} tok: {dis}")

        results[lab] = {"grid": grid, "latency_ms": latency, "distractors": dis}

    data = {"data_source": "real API calls", "lengths": lengths,
            "depths": depths, "trials": args.trials,
            "models": list(results), "results": results}
    realrun.save(HERE, data)
    print("\nwrote results/results.json and dashboard/data.js")


if __name__ == "__main__":
    main()
