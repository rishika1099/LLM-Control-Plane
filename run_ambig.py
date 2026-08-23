#!/usr/bin/env python3
"""Detect ambiguous questions by answer entropy, and generate clarifying questions.

    python3 run_ambig.py

For each question, sample several answers, compute the entropy of the answer clusters,
and use it to classify the question as ambiguous or clear. Score against the labels
(ROC AUC and best-threshold accuracy). For the questions flagged ambiguous, generate a
clarifying question and measure how much it reduces answer entropy, which is the real
information-theoretic quantity the tool is supposed to deliver.
"""
from __future__ import annotations

import json
import os
import time

import numpy as np

from ambig.config import DASHBOARD, RESULTS
from ambig.detect import Sampler, answer_entropy
from ambig.questions import build


def roc_auc(scores, labels) -> float:
    pos = [s for s, l in zip(scores, labels) if l]
    neg = [s for s, l in zip(scores, labels) if not l]
    if not pos or not neg:
        return 0.5
    wins = sum(1 for p in pos for n in neg if p > n) + 0.5 * sum(1 for p in pos for n in neg if p == n)
    return wins / (len(pos) * len(neg))


def best_threshold(scores, labels):
    best_acc, best_t = 0, 0.5
    for t in np.linspace(0, 1, 41):
        acc = np.mean([(s >= t) == l for s, l in zip(scores, labels)])
        if acc > best_acc:
            best_acc, best_t = acc, t
    return best_t, best_acc


def main() -> None:
    began = time.time()
    sampler = Sampler()
    questions = build()
    print(f"{len(questions)} questions ({sum(q.ambiguous for q in questions)} ambiguous)", flush=True)

    rows = []
    for q in questions:
        answers = sampler.sample(q.text)
        entropy, clusters = answer_entropy(answers)
        rows.append({
            "question": q.text, "ambiguous": q.ambiguous, "axis": q.axis,
            "entropy": round(entropy, 4), "n_clusters": len(clusters),
            "clusters": clusters, "answers": answers[:4],
        })
        print(f"  [{'A' if q.ambiguous else 'C'}] H={entropy:.2f} clusters={len(clusters)}  {q.text[:45]}", flush=True)

    scores = [r["entropy"] for r in rows]
    labels = [r["ambiguous"] for r in rows]
    auc = roc_auc(scores, labels)
    thresh, acc = best_threshold(scores, labels)
    print(f"  detection AUC {auc:.3f}, best-threshold accuracy {acc:.3f} at H>={thresh:.2f}", flush=True)

    # Clarifying-question loop on the flagged-ambiguous items.
    print("  generating clarifying questions and measuring entropy reduction", flush=True)
    reductions = []
    for r in rows:
        if r["entropy"] < thresh:
            continue
        clar = sampler.clarify(r["question"])
        # Simulate the user answering the clarifying question: a concrete, specified rewrite.
        resolved = sampler.disambiguate(r["question"], clar)
        r["resolved_question"] = resolved
        new_answers = sampler.sample(resolved)
        new_entropy, _ = answer_entropy(new_answers)
        r["clarifying_question"] = clar
        r["entropy_after"] = round(new_entropy, 4)
        r["entropy_reduction"] = round(r["entropy"] - new_entropy, 4)
        if r["ambiguous"]:
            reductions.append(r["entropy_reduction"])
        print(f"    '{r['question'][:35]}' -> H {r['entropy']:.2f}->{new_entropy:.2f}  Q: {clar[:50]}", flush=True)

    payload = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runtime_seconds": round(time.time() - began, 1),
        "n_questions": len(questions),
        "n_ambiguous": int(sum(labels)),
        "detection": {"auc": round(auc, 4), "threshold": round(thresh, 3), "accuracy": round(acc, 4)},
        "mean_entropy_ambiguous": round(float(np.mean([r["entropy"] for r in rows if r["ambiguous"]])), 4),
        "mean_entropy_clear": round(float(np.mean([r["entropy"] for r in rows if not r["ambiguous"]])), 4),
        "mean_entropy_reduction": round(float(np.mean(reductions)), 4) if reductions else None,
        "rows": rows,
    }
    os.makedirs(RESULTS, exist_ok=True)
    os.makedirs(DASHBOARD, exist_ok=True)
    json.dump(payload, open(os.path.join(RESULTS, "ambig.json"), "w"), indent=2)
    with open(os.path.join(DASHBOARD, "data.js"), "w") as handle:
        handle.write("window.AMBIG = ")
        json.dump(payload, handle, indent=2)
        handle.write(";\n")
    print(f"\ndone in {time.time() - began:.1f}s -> results/ambig.json", flush=True)


if __name__ == "__main__":
    main()
