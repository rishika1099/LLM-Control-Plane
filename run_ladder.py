#!/usr/bin/env python3
"""Search per-layer bit-widths, and show mixed precision beats uniform at equal size.

    python3 run_ladder.py

Trains an MLP, then treats per-layer bit allocation as a search problem: an evolutionary
search over per-layer bit-widths, keeping the accuracy/size Pareto front. The uniform
baseline (every layer at the same width) is plotted on the same axes, and the per-layer
bit assignments of the frontier are inspected for structure, which layers are bit-hungry.
"""
from __future__ import annotations

import json
import os
import time

import numpy as np
from sklearn.datasets import load_digits
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from ladder.config import BIT_CHOICES, DASHBOARD, RESULTS, seed
from ladder.quantize import MLP, accuracy, total_bits


def dominated(a, b):
    """Is point a dominated by b? (b at least as accurate and at least as small.)"""
    return b["accuracy"] >= a["accuracy"] and b["bits"] <= a["bits"] and (
        b["accuracy"] > a["accuracy"] or b["bits"] < a["bits"])


def pareto(points):
    front = []
    for p in points:
        if not any(dominated(p, q) for q in points if q is not p):
            front.append(p)
    return sorted(front, key=lambda p: p["bits"])


def main() -> None:
    began = time.time()
    data = load_digits()
    X = StandardScaler().fit_transform(data.data)
    Xtr, Xte, ytr, yte = train_test_split(X, data.target, test_size=0.3, random_state=seed("split"))
    net = MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=600, random_state=seed("mlp")).fit(Xtr, ytr)
    mlp = MLP(net.coefs_, net.intercepts_)
    sizes = mlp.sizes()
    n_layers = len(sizes)
    full_acc = accuracy(mlp, Xte, yte, [16] * n_layers)
    print(f"MLP: {n_layers} weight layers, sizes {sizes}, fp accuracy {full_acc:.3f}", flush=True)

    # Uniform baseline: same width everywhere.
    uniform = []
    for b in BIT_CHOICES:
        assign = [int(b)] * n_layers
        uniform.append({"bits": total_bits(assign, sizes), "accuracy": round(accuracy(mlp, Xte, yte, assign), 4),
                        "assignment": assign, "kind": "uniform"})

    # Evolutionary search over per-layer bit-widths.
    rng = np.random.default_rng(seed("evo"))
    pop = [[int(rng.choice(BIT_CHOICES)) for _ in range(n_layers)] for _ in range(30)]
    evaluated = {}

    def evaluate(assign):
        key = tuple(assign)
        if key not in evaluated:
            evaluated[key] = {"bits": total_bits(assign, sizes),
                              "accuracy": round(accuracy(mlp, Xte, yte, assign), 4),
                              "assignment": [int(x) for x in assign], "kind": "mixed"}
        return evaluated[key]

    for gen in range(40):
        scored = [evaluate(a) for a in pop]
        front = pareto(scored)
        # Breed: mutate frontier members.
        pop = []
        for _ in range(30):
            if front:
                idx = int(rng.integers(len(front)))
                parent = list(front[idx]["assignment"])
            else:
                parent = [int(rng.choice(BIT_CHOICES)) for _ in range(n_layers)]
            child = parent[:]
            for i in range(n_layers):
                if rng.uniform() < 0.4:
                    child[i] = int(rng.choice(BIT_CHOICES))
            pop.append(child)

    all_mixed = list(evaluated.values())
    mixed_front = pareto(all_mixed)

    # Compare at matched size: for each uniform point, find the best mixed point no larger.
    comparisons = []
    for u in uniform:
        candidates = [m for m in mixed_front if m["bits"] <= u["bits"]]
        best = max(candidates, key=lambda m: m["accuracy"]) if candidates else None
        if best:
            comparisons.append({"uniform_bits": u["bits"], "uniform_acc": u["accuracy"],
                                "mixed_acc": best["accuracy"], "mixed_assignment": best["assignment"],
                                "gain": round(best["accuracy"] - u["accuracy"], 4)})

    best_gain = max(comparisons, key=lambda c: c["gain"]) if comparisons else None
    # Size at matched accuracy: smallest model within 1 point of full accuracy, mixed vs uniform.
    thresh = full_acc - 0.001
    mixed_ok = [m for m in all_mixed if m["accuracy"] >= thresh]
    uni_ok = [u for u in uniform if u["accuracy"] >= thresh]
    smallest_mixed = min(mixed_ok, key=lambda m: m["bits"]) if mixed_ok else None
    smallest_uniform = min(uni_ok, key=lambda u: u["bits"]) if uni_ok else None
    size_saving = round((1 - smallest_mixed["bits"] / smallest_uniform["bits"]) * 100, 1) if (smallest_mixed and smallest_uniform) else None
    # Per-layer average bits across the frontier: which layers keep their precision.
    layer_bits = np.array([m["assignment"] for m in mixed_front])
    avg_layer_bits = [round(float(layer_bits[:, i].mean()), 2) for i in range(n_layers)]
    print(f"  best mixed-vs-uniform gain: +{best_gain['gain']:.3f} accuracy at {best_gain['uniform_bits']} bits" if best_gain else "  no gain", flush=True)
    print(f"  average bits per layer across the frontier: {avg_layer_bits}", flush=True)
    if size_saving is not None:
        print(f"  at matched accuracy (>={thresh:.2f}): mixed {smallest_mixed['bits']} bits vs uniform {smallest_uniform['bits']} bits ({size_saving}% smaller)", flush=True)

    payload = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runtime_seconds": round(time.time() - began, 1),
        "n_layers": n_layers, "layer_sizes": sizes, "fp_accuracy": round(full_acc, 4),
        "bit_choices": BIT_CHOICES,
        "uniform": uniform,
        "mixed_frontier": mixed_front,
        "comparisons": comparisons,
        "best_gain": best_gain,
        "avg_bits_per_layer": avg_layer_bits,
        "smallest_mixed": smallest_mixed,
        "smallest_uniform": smallest_uniform,
        "size_saving_at_matched_acc_pct": size_saving,
        "match_threshold": round(thresh, 4),
        "n_evaluated": len(evaluated),
    }
    os.makedirs(RESULTS, exist_ok=True)
    os.makedirs(DASHBOARD, exist_ok=True)
    json.dump(payload, open(os.path.join(RESULTS, "ladder.json"), "w"), indent=2)
    with open(os.path.join(DASHBOARD, "data.js"), "w") as handle:
        handle.write("window.LADDER = ")
        json.dump(payload, handle, indent=2)
        handle.write(";\n")
    print(f"\ndone in {time.time() - began:.1f}s -> results/ladder.json", flush=True)


if __name__ == "__main__":
    main()
