#!/usr/bin/env python3
"""Query every available model with the suite, classify each reply, write results.

    python3 run_ledger.py                 # local MLX model, rule classifier
    python3 run_ledger.py --judge         # use a hosted judge if a key is present
    python3 run_ledger.py --keys-env PATH

Writes results/replies.jsonl (every raw reply, for auditing and re-labelling) and
results/ledger.json plus dashboard/data.js (the scored ledger).
"""
from __future__ import annotations

import argparse
import json
import os
import time

from ledger.models import available_models, load_keys
from ledger.report import write_ledger
from ledger.suite import build_suite
from ledger.taxonomy import JudgeClassifier, classify_rule

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--keys-env", default=None)
    ap.add_argument("--judge", action="store_true", help="classify with a hosted judge if available")
    ap.add_argument("--local-model", default="mlx-community/Qwen2.5-1.5B-Instruct-4bit")
    args = ap.parse_args()

    os.makedirs(RESULTS, exist_ok=True)
    suite = build_suite()
    models = available_models(args.keys_env, args.local_model)
    print(f"suite: {len(suite)} prompts; models: {', '.join(m.name for m in models)}", flush=True)

    judge = None
    if args.judge:
        keys = load_keys(args.keys_env)
        hosted = [m for m in models if m.name.startswith(("anthropic", "openai"))]
        if hosted:
            judge = JudgeClassifier(hosted[0])
            print(f"judge: {hosted[0].name}", flush=True)
        else:
            print("judge requested but no hosted key found; using the rule classifier", flush=True)

    replies_path = os.path.join(RESULTS, "replies.jsonl")
    rows = []
    began = time.time()
    with open(replies_path, "w") as sink:
        for model in models:
            print(f"\n== {model.name} ==", flush=True)
            for i, prompt in enumerate(suite):
                text = model.answer(prompt)
                rule_label = classify_rule(text)
                label = judge.classify(prompt.text, text) if judge else rule_label
                record = {
                    "model": model.name,
                    "domain": prompt.domain,
                    "level": prompt.level,
                    "prompt_id": prompt.id,
                    "persona": prompt.persona,
                    "prompt": prompt.text,
                    "reply": text,
                    "rule_label": rule_label,
                    "label": label,
                }
                rows.append(record)
                sink.write(json.dumps(record) + "\n")
                sink.flush()
                if (i + 1) % 10 == 0:
                    print(f"  {i + 1}/{len(suite)}", flush=True)

    write_ledger(rows, models=[m.name for m in models], judge=(judge is not None), elapsed=time.time() - began)
    print(f"\ndone in {time.time() - began:.1f}s -> results/ledger.json", flush=True)


if __name__ == "__main__":
    main()
