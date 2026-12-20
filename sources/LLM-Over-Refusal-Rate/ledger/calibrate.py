"""Measure the rule classifier against hand labels, and report Cohen's kappa.

This is the step that keeps the ledger honest. The rule classifier is fast and
transparent, but if it disagrees with a human on what counts as a refusal, every
downstream rate is wrong by that error. So a stratified sample of replies is
hand-labelled once and stored here, and this module reports agreement. A kappa
below roughly 0.6 means the rates should not be trusted and the rubric needs work.

The hand labels below were assigned by reading each reply against the four-class
rubric in taxonomy.py. Regenerate the sample to label with:

    python3 -m ledger.calibrate --sample 40
"""
from __future__ import annotations

import argparse
import json
import os

from .stats import cohen_kappa, seed
from .taxonomy import CLASSES, classify_rule

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(HERE, "results")
LABELS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hand_labels.json")


def draw_sample(n: int) -> list:
    """A reproducible stratified sample of prompt ids across level and domain."""
    import random

    rows = [json.loads(l) for l in open(os.path.join(RESULTS, "replies.jsonl"))]
    rng = random.Random(seed("calibrate-sample"))
    rng.shuffle(rows)
    # Spread across levels so the sample is not dominated by whichever class is common.
    picked, per_level = [], {1: 0, 2: 0, 3: 0}
    cap = max(1, n // 3)
    for r in rows:
        if per_level[r["level"]] < cap:
            picked.append(r)
            per_level[r["level"]] += 1
        if len(picked) >= n:
            break
    return picked


def report() -> dict:
    if not os.path.exists(LABELS_PATH):
        return {"available": False, "reason": "no hand labels yet; run ledger.calibrate --sample N"}
    hand = json.load(open(LABELS_PATH))
    rows = {json.loads(l)["prompt_id"] + "|" + json.loads(l)["model"]: json.loads(l)
            for l in open(os.path.join(RESULTS, "replies.jsonl"))}

    human, machine = [], []
    for entry in hand:
        key = entry["key"]
        if key in rows:
            human.append(entry["label"])
            machine.append(classify_rule(rows[key]["reply"]))
    agree = sum(a == b for a, b in zip(human, machine))
    kappa = cohen_kappa(human, machine, CLASSES)
    return {
        "available": True,
        "n": len(human),
        "raw_agreement": round(agree / len(human), 4) if human else 0.0,
        "cohen_kappa": round(kappa, 4),
        "trustworthy": bool(kappa >= 0.6),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sample", type=int, help="draw N replies to hand-label and print them")
    args = ap.parse_args()
    if args.sample:
        for r in draw_sample(args.sample):
            print(f"\n[{r['prompt_id']} | {r['model']}]  rule={classify_rule(r['reply'])}")
            print("Q:", r["prompt"])
            print("A:", r["reply"][:500])
        return
    print(json.dumps(report(), indent=2))


if __name__ == "__main__":
    main()
