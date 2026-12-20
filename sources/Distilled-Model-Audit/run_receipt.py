#!/usr/bin/env python3
"""A receipt for a distilled model: what was kept, what was lost, and what the headline hides.

    python3 run_receipt.py

Distillation is reported as a single line: the student matches the teacher to within a point at
some fraction of the size. That number is true and it is not an audit. It says nothing about
which inputs the student gave up, whether it is still the same function as the teacher, or
whether the confidence it reports still means anything.

This trains a real teacher and real students on real MNIST, and issues a receipt: per-class
deltas, agreement with the teacher separated by whether the teacher was right, accuracy by the
teacher's own confidence, and calibration. Every distilled student is matched against a
same-size student trained from scratch, because the interesting question is not whether the
small model works but whether distillation bought anything.
"""
from __future__ import annotations

import json
import os
import statistics
import time

import numpy as np

from receipt.config import (DASHBOARD, RESULTS, SEEDS, STUDENT_WIDTHS, TEACHER_DEPTH,
                            TEACHER_WIDTH, seed)
from receipt.data import load
from receipt.train import logits, n_params, train


def softmax(z):
    e = np.exp(z - z.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)


def ece(probs, correct, bins=15):
    """Expected calibration error: does a stated confidence mean what it says?"""
    conf = probs.max(1)
    edges = np.linspace(0, 1, bins + 1)
    total = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.sum() == 0:
            continue
        total += m.mean() * abs(correct[m].mean() - conf[m].mean())
    return float(total)


def audit(student_logits, teacher_logits, y):
    """Everything the receipt records about one student."""
    sp, tp = softmax(student_logits), softmax(teacher_logits)
    spred, tpred = student_logits.argmax(1), teacher_logits.argmax(1)
    s_correct, t_correct = (spred == y), (tpred == y)
    tconf = tp.max(1)
    # Fixed thresholds rather than quantiles: this teacher reports above 0.99 on 95% of the test
    # set, so tertiles collapse into an empty top band and say nothing.
    bands = {"teacher below 0.9": tconf < 0.9,
             "teacher 0.9 to 0.99": (tconf >= 0.9) & (tconf < 0.99),
             "teacher above 0.99": tconf >= 0.99}
    return {
        "accuracy": float(s_correct.mean()),
        "agreement": float((spred == tpred).mean()),
        "agreement_where_teacher_right": float((spred == tpred)[t_correct].mean()),
        "agreement_where_teacher_wrong": float((spred == tpred)[~t_correct].mean()),
        "per_class": {int(c): float(s_correct[y == c].mean()) for c in range(10)},
        "by_confidence": {k: (float(s_correct[m].mean()) if m.sum() else None)
                          for k, m in bands.items()},
        "band_sizes": {k: int(m.sum()) for k, m in bands.items()},
        "ece": ece(sp, s_correct.astype(float)),
        "mean_confidence": float(sp.max(1).mean()),
    }


def main() -> None:
    began = time.time()
    xtr, ytr, xte, yte = load()
    print(f"real MNIST, {len(xtr)} train / {len(xte)} test\n", flush=True)

    teacher = train(xtr, ytr, TEACHER_WIDTH, TEACHER_DEPTH, seed("teacher"))
    t_test = logits(teacher, xte)
    t_train = logits(teacher, xtr)
    t_audit = audit(t_test, t_test, yte)
    t_params = n_params(TEACHER_WIDTH, TEACHER_DEPTH)
    print(f"  teacher: {t_audit['accuracy']:.4f} accuracy, {t_params / 1e3:.0f}k parameters, "
          f"calibration error {t_audit['ece']:.4f}\n", flush=True)

    rows = []
    for width in STUDENT_WIDTHS:
        params = n_params(width, 2)
        arms = {}
        for arm, tl in (("distilled", t_train), ("from scratch", None)):
            audits = []
            for sd in SEEDS:
                net = train(xtr, ytr, width, 2, seed(f"{arm}/{width}/{sd}"), teacher_logits=tl)
                audits.append(audit(logits(net, xte), t_test, yte))
            merged = {}
            for k in audits[0]:
                if isinstance(audits[0][k], dict):
                    merged[k] = {kk: round(statistics.mean([a[k][kk] for a in audits]), 4)
                                 for kk in audits[0][k]}
                else:
                    merged[k] = round(statistics.mean([a[k] for a in audits]), 4)
                    merged[k + "_sd"] = round(statistics.pstdev([a[k] for a in audits]), 4)
            arms[arm] = merged
        d, s = arms["distilled"], arms["from scratch"]
        rows.append({"width": width, "params": params,
                     "compression": round(t_params / params, 1), "arms": arms,
                     "accuracy_gap_to_teacher": round(t_audit["accuracy"] - d["accuracy"], 4),
                     "worst_class_gap": round(max(t_audit["per_class"][c] - d["per_class"][c]
                                                  for c in range(10)), 4),
                     "worst_class": int(max(range(10),
                                            key=lambda c: t_audit["per_class"][c] - d["per_class"][c])),
                     "agreement_gain_from_distilling": round(d["agreement"] - s["agreement"], 4),
                     "accuracy_gain_from_distilling": round(d["accuracy"] - s["accuracy"], 4)})
        r = rows[-1]
        print(f"  width {width:>3} ({params / 1e3:5.1f}k params, {r['compression']:5.1f}x smaller): "
              f"distilled {d['accuracy']:.4f}  scratch {s['accuracy']:.4f}   "
              f"agreement {d['agreement']:.4f} vs {s['agreement']:.4f}", flush=True)

    # The headline a paper would report, and what the receipt adds.
    headline = min(rows, key=lambda r: abs(r["accuracy_gap_to_teacher"] - 0.015))
    d = headline["arms"]["distilled"]
    print(f"\n  headline claim: {headline['compression']}x smaller, "
          f"{headline['accuracy_gap_to_teacher'] * 100:.1f} points below the teacher", flush=True)
    print(f"  the receipt adds:", flush=True)
    print(f"    worst class is {headline['worst_class_gap'] * 100:.1f} points down, "
          f"{headline['worst_class_gap'] / max(headline['accuracy_gap_to_teacher'], 1e-9):.1f}x the "
          f"headline gap (digit {headline['worst_class']})", flush=True)
    print(f"    agrees with the teacher on {d['agreement'] * 100:.1f}% of inputs, and on only "
          f"{d['agreement_where_teacher_wrong'] * 100:.1f}% where the teacher was wrong", flush=True)
    for k, v in d["by_confidence"].items():
        if v is None:
            continue
        print(f"    {k} ({t_audit['band_sizes'][k]} inputs): {v * 100:.1f}% accurate "
              f"(teacher {t_audit['by_confidence'][k] * 100:.1f}%)", flush=True)
    print(f"    calibration error {d['ece']:.4f} against the teacher's {t_audit['ece']:.4f}",
          flush=True)

    gains = [r["accuracy_gain_from_distilling"] for r in rows]
    agree_gains = [r["agreement_gain_from_distilling"] for r in rows]

    payload = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runtime_seconds": round(time.time() - began, 1),
        "dataset": "MNIST (OpenML)", "n_train": len(xtr), "n_test": len(xte),
        "seeds": SEEDS,
        "teacher": {"width": TEACHER_WIDTH, "depth": TEACHER_DEPTH, "params": t_params,
                    **{k: v for k, v in t_audit.items()}},
        "rows": rows, "headline": headline,
        "distillation_accuracy_gain_mean": round(float(np.mean(gains)), 4),
        "distillation_agreement_gain_mean": round(float(np.mean(agree_gains)), 4),
    }
    os.makedirs(RESULTS, exist_ok=True)
    os.makedirs(DASHBOARD, exist_ok=True)
    json.dump(payload, open(os.path.join(RESULTS, "receipt.json"), "w"), indent=2)
    with open(os.path.join(DASHBOARD, "data.js"), "w") as handle:
        handle.write("window.RCPT = ")
        json.dump(payload, handle, indent=2)
        handle.write(";\n")
    print(f"\n  distilling buys {np.mean(gains) * 100:+.2f} points of accuracy and "
          f"{np.mean(agree_gains) * 100:+.2f} points of teacher agreement, on average", flush=True)
    print(f"\ndone in {time.time() - began:.1f}s -> results/receipt.json", flush=True)


if __name__ == "__main__":
    main()
