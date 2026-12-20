"""NOTE: this is the SIMULATED runner. It writes to results/simulated.json
and dashboard/data_simulated.js so it can never overwrite the real
measurements produced by run_real.py (results/results.json, dashboard/data.js).
"""
"""Self-consistency lab: does agreement across reasoning chains predict correctness?"""

import json
import os
import random
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
N_PROBLEMS = 1000
CORRECT = "A"
DISTRACTORS = ["B", "C", "D", "E"]


def sample_chain(difficulty, rng):
    """One reasoning chain: (answer, model_confidence, verifier_score).

    Wrong answers are skewed toward a shared 'tempting' distractor (B), so
    incorrect chains correlate; that is what breaks naive agreement-as-confidence.
    """
    p_correct = 0.93 - 0.62 * difficulty
    correct = rng.random() < p_correct
    if correct:
        ans = CORRECT
    else:
        ans = rng.choices(DISTRACTORS, weights=[0.62, 0.2, 0.12, 0.06])[0]
    conf = min(1, max(0, rng.gauss(0.75 if correct else 0.62, 0.15)))
    verifier = min(1, max(0, rng.gauss(0.8 if correct else 0.45, 0.22)))
    return ans, conf, verifier


def select(chains, strategy):
    answers = [c[0] for c in chains]
    if strategy == "single-chain":
        return answers[0]
    if strategy == "majority":
        return Counter(answers).most_common(1)[0][0]
    if strategy == "weighted":
        w = Counter()
        for a, conf, _ in chains:
            w[a] += conf
        return w.most_common(1)[0][0]
    if strategy == "best-of-n":
        return max(chains, key=lambda c: c[2])[0]
    if strategy == "verifier-rerank":
        top = sorted(chains, key=lambda c: -c[2])[: max(1, len(chains) // 2)]
        return Counter(a for a, _, _ in top).most_common(1)[0][0]
    raise ValueError(strategy)


STRATEGIES = ["single-chain", "majority", "weighted", "best-of-n", "verifier-rerank"]


def main():
    rng = random.Random(31)
    problems = [rng.random() for _ in range(N_PROBLEMS)]

    # 1. accuracy vs n per strategy
    ns = [1, 3, 5, 7, 9, 15]
    acc_vs_n = {s: [] for s in STRATEGIES}
    for n in ns:
        runs = {s: 0 for s in STRATEGIES}
        r2 = random.Random(100 + n)
        for d in problems:
            chains = [sample_chain(d, r2) for _ in range(n)]
            for s in STRATEGIES:
                if s == "single-chain" and n > 1:
                    pick = chains[0][0]
                else:
                    pick = select(chains, s)
                runs[s] += 1 if pick == CORRECT else 0
        for s in STRATEGIES:
            acc_vs_n[s].append(round(runs[s] / N_PROBLEMS * 100, 1))

    # 2. calibration: agreement bin vs empirical accuracy (n=5, majority)
    bins = [(0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 0.999), (0.999, 1.01)]
    bin_labels = ["2/5", "3/5", "up to 4/5", "4/5", "5/5"]
    cal = {"labels": bin_labels, "agreement": [], "accuracy": [], "count": []}
    r3 = random.Random(200)
    ece_num = 0.0
    samples = []
    for d in problems:
        chains = [sample_chain(d, r3) for _ in range(5)]
        answers = [c[0] for c in chains]
        top, votes = Counter(answers).most_common(1)[0]
        agree = votes / 5
        samples.append((agree, 1 if top == CORRECT else 0))
    for (lo, hi), lab in zip(bins, bin_labels):
        sub = [(a, c) for a, c in samples if lo <= a < hi]
        if not sub:
            cal["agreement"].append(None)
            cal["accuracy"].append(None)
            cal["count"].append(0)
            continue
        mean_a = sum(a for a, _ in sub) / len(sub)
        mean_c = sum(c for _, c in sub) / len(sub)
        cal["agreement"].append(round(mean_a * 100, 1))
        cal["accuracy"].append(round(mean_c * 100, 1))
        cal["count"].append(len(sub))
        ece_num += len(sub) * abs(mean_a - mean_c)
    ece = round(ece_num / len(samples) * 100, 1)

    # 3. unanimity by difficulty: P(correct | 5/5 agree) per difficulty bucket
    unani = {"buckets": ["easy", "medium", "hard"], "p_correct": []}
    r4 = random.Random(300)
    for lo, hi in [(0.0, 0.33), (0.33, 0.66), (0.66, 1.0)]:
        hits, tot = 0, 0
        for d in [p for p in problems if lo <= p < hi]:
            for _ in range(3):  # oversample for stable estimate
                chains = [sample_chain(d, r4) for _ in range(5)]
                top, votes = Counter(c[0] for c in chains).most_common(1)[0]
                if votes == 5:
                    tot += 1
                    hits += 1 if top == CORRECT else 0
        unani["p_correct"].append(round(hits / max(1, tot) * 100, 1))

    n5 = {s: acc_vs_n[s][ns.index(5)] for s in STRATEGIES}
    headline = {
        "majority_gain_pts": round(n5["majority"] - n5["single-chain"], 1),
        "unanimous_hard_acc": unani["p_correct"][2],
        "ece_pct": ece,
        "best_n5": max(n5, key=n5.get),
        "best_n5_acc": max(n5.values()),
    }

    data = {"n_problems": N_PROBLEMS, "ns": ns, "acc_vs_n": acc_vs_n,
            "calibration": cal, "unanimity": unani, "n5": n5, "headline": headline}

    with open(os.path.join(HERE, "results", "simulated.json"), "w") as f:
        json.dump(data, f, indent=2)
    with open(os.path.join(HERE, "dashboard", "data_simulated.js"), "w") as f:
        f.write("window.DATA = " + json.dumps(data) + ";\n")

    print(f"accuracy at n=5: {n5}")
    print(f"P(correct | unanimous) by difficulty: {unani['p_correct']}")
    print(f"ECE: {ece}%  headline: {headline}")


if __name__ == "__main__":
    main()
