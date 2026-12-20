#!/usr/bin/env python3
"""Sweep quantisation, speculative decoding, and prompt length; measure everything.

    python3 run_sweep.py            # measure throughput, memory, accuracy (+ energy if available)
    python3 run_sweep.py --quick    # a fast subset for a smoke test

Energy is measured when a power sampler is available. The most accurate one,
powermetrics, needs root, so for real joules run:

    sudo python3 run_sweep.py

Without root the harness falls back to the on-battery ioreg sampler, and if the
machine is on AC with no sudo it reports every other axis and leaves the energy
columns empty rather than fabricating them.

Writes results/sweep.json and dashboard/data.js.
"""
from __future__ import annotations

import argparse
import json
import os
import time

from mlx_lm import load

from jpt.bench import measure
from jpt.power import best_sampler, sampler_status
from jpt.report import write_report
from jpt.task import grade, problems

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")

# (label, model repo, optional draft repo for speculative decoding)
CONFIGS = [
    ("1.5B-4bit", "mlx-community/Qwen2.5-1.5B-Instruct-4bit", None),
    ("1.5B-8bit", "mlx-community/Qwen2.5-1.5B-Instruct-8bit", None),
    ("1.5B-bf16", "mlx-community/Qwen2.5-1.5B-Instruct-bf16", None),
    ("0.5B-4bit", "mlx-community/Qwen2.5-0.5B-Instruct-4bit", None),
    ("1.5B-4bit+spec", "mlx-community/Qwen2.5-1.5B-Instruct-4bit", "mlx-community/Qwen2.5-0.5B-Instruct-4bit"),
]


def render(tokenizer, question: str) -> str:
    from jpt.task import PROMPT_TEMPLATE

    messages = [{"role": "user", "content": PROMPT_TEMPLATE.format(q=question)}]
    return tokenizer.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--max-tokens", type=int, default=256)
    args = ap.parse_args()

    os.makedirs(RESULTS, exist_ok=True)
    sampler = best_sampler()
    status = sampler_status()
    print(f"power samplers available: {status}", flush=True)
    print(f"using: {sampler.name if sampler else 'none (throughput/memory/accuracy only)'}", flush=True)

    tasks = problems(limit=4 if args.quick else 12)
    configs = CONFIGS[:2] if args.quick else CONFIGS

    rows = []
    began = time.time()
    for label, repo, draft_repo in configs:
        print(f"\n== {label} ==", flush=True)
        model, tokenizer = load(repo)
        draft_model = None
        if draft_repo:
            draft_model, _ = load(draft_repo)

        # Warm up so the first measured run is not paying for lazy init.
        measure(model, tokenizer, render(tokenizer, tasks[0][0]), 16)

        correct = 0
        per_run = []
        for question, gold in tasks:
            prompt_text = render(tokenizer, question)
            result = measure(
                model, tokenizer, prompt_text, args.max_tokens,
                sampler=sampler, draft_model=draft_model,
            )
            # Re-generate deterministically for grading text (measure() discards it).
            from jpt.bench import generate_once

            text, _, _ = generate_once(model, tokenizer, prompt_text, args.max_tokens, draft_model)
            ok = grade(text, gold)
            correct += int(ok)
            per_run.append(result)

        agg = {
            "config": label,
            "repo": repo,
            "speculative": draft_repo,
            "accuracy": round(correct / len(tasks), 4),
            "n_problems": len(tasks),
            "tokens_per_second": round(sum(r.tokens_per_second for r in per_run) / len(per_run), 2),
            "peak_memory_gb": round(max(r.peak_memory_gb for r in per_run), 3),
            "mean_gen_tokens": round(sum(r.gen_tokens for r in per_run) / len(per_run), 1),
        }
        energy_runs = [r for r in per_run if r.joules_per_token is not None and r.baseline_ok]
        if energy_runs:
            agg["joules_per_token"] = round(sum(r.joules_per_token for r in energy_runs) / len(energy_runs), 4)
            agg["mean_watts"] = round(sum(r.mean_watts for r in energy_runs) / len(energy_runs), 2)
            agg["idle_watts"] = round(sum(r.idle_watts for r in energy_runs) / len(energy_runs), 2)
            agg["energy_runs_kept"] = len(energy_runs)
            agg["energy_runs_total"] = len([r for r in per_run if r.joules_per_token is not None])
        rows.append(agg)
        summary = f"acc {agg['accuracy']:.2f}  {agg['tokens_per_second']:.1f} tok/s  {agg['peak_memory_gb']:.2f} GB"
        if "joules_per_token" in agg:
            summary += f"  {agg['joules_per_token']:.3f} J/tok"
        print(f"  {summary}", flush=True)

    write_report(rows, sampler=(sampler.name if sampler else None), status=status, elapsed=time.time() - began)
    print(f"\ndone in {time.time() - began:.1f}s -> results/sweep.json", flush=True)


if __name__ == "__main__":
    main()
