"""NOTE: this is the SIMULATED runner. It writes to results/simulated.json
and dashboard/data_simulated.js so it can never overwrite the real
measurements produced by run_real.py (results/results.json, dashboard/data.js).
"""
"""Context-window stress test: retrieval by depth, hops, distractors, and cost."""

import json
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
LENGTHS = [1000, 4000, 8000, 16000, 32000, 64000, 128000]
DEPTHS = [0.0, 0.25, 0.5, 0.75, 1.0]
TRIALS = 60


def probe(ctx_len, depth, n_distractors, hops, rng):
    """Simulated single retrieval probe. Returns True if the model answers right.

    Reproduces the lost-in-the-middle U-shape: recency and primacy survive long
    context, mid-document recall decays with length. Distractors and hops
    multiply in as independent penalties.
    """
    length_strain = min(1.0, math.log(ctx_len / 1000 + 1) / math.log(129))
    # U-shape: 0 at edges, 1 at the exact middle
    mid = 1 - abs(depth - 0.5) * 2
    base = 0.985 - 0.42 * length_strain * (0.25 + 0.75 * mid)
    base *= (1 - 0.045 * n_distractors * (0.5 + 0.5 * length_strain))
    base *= (0.92 ** max(0, hops - 1))
    return rng.random() < max(0.05, base)


def acc(ctx_len, depth=0.5, n_distractors=0, hops=1, seed=0):
    rng = random.Random(hash((ctx_len, depth, n_distractors, hops, seed)) & 0xFFFFFFFF)
    hits = sum(probe(ctx_len, depth, n_distractors, hops, rng) for _ in range(TRIALS))
    return round(hits / TRIALS * 100, 1)


def main():
    # 1. depth x length heatmap (single needle, no distractors)
    heat = {"depths": [f"{int(d*100)}%" for d in DEPTHS],
            "lengths": [f"{l//1000}k" for l in LENGTHS],
            "values": [[acc(l, d) for l in LENGTHS] for d in DEPTHS]}

    # 2. multi-hop vs length
    hops_data = {"lengths": [f"{l//1000}k" for l in LENGTHS],
                 "series": {f"{h} hops": [acc(l, 0.5, 0, h, seed=h) for l in LENGTHS]
                            for h in [1, 2, 3, 4]}}

    # 3. instruction retention: instruction at position 0, task at the end
    retention = {"lengths": [f"{l//1000}k" for l in LENGTHS],
                 "acc": [acc(l, 0.0, 0, 1, seed=9) for l in LENGTHS]}

    # 4. distractor sensitivity at 32k
    distract = {"counts": [0, 3, 8],
                "acc": [acc(32000, 0.5, n, seed=5) for n in [0, 3, 8]]}

    # 5. cost curves (analytical, mirrors project 01's model)
    ttft, kv_gb = [], []
    for l in LENGTHS:
        t = 2 * 7e9 * l / (240e12) * 1000 + (l / 8192) ** 2 * 45 + 8
        ttft.append(round(t, 0))
        kv_gb.append(round(l * 131072 / 1e9, 2))
    cost = {"lengths": [f"{l//1000}k" for l in LENGTHS], "ttft_ms": ttft, "kv_gb": kv_gb}

    mid_drop = heat["values"][2][0] - heat["values"][2][-1]
    edge_drop = heat["values"][0][0] - heat["values"][0][-1]
    headline = {
        "mid_drop_pts": round(mid_drop, 1),
        "edge_drop_pts": round(edge_drop, 1),
        "hop4_acc_128k": hops_data["series"]["4 hops"][-1],
        "kv_gb_128k": kv_gb[-1],
    }

    data = {"heat": heat, "hops": hops_data, "retention": retention,
            "distract": distract, "cost": cost, "headline": headline,
            "trials": TRIALS}

    with open(os.path.join(HERE, "results", "simulated.json"), "w") as f:
        json.dump(data, f, indent=2)
    with open(os.path.join(HERE, "dashboard", "data_simulated.js"), "w") as f:
        f.write("window.DATA = " + json.dumps(data) + ";\n")

    print("depth x length accuracy:")
    for d, row in zip(heat["depths"], heat["values"]):
        print(f"  depth {d:>4s}: {row}")
    print(f"headline: {headline}")


if __name__ == "__main__":
    main()
