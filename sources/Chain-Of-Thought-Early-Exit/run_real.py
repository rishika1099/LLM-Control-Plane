"""TokenBudget - REAL early-exit reasoning controller, measured on Apple Silicon.

The question: while a model is reasoning out loud, can we detect that its answer
has already settled and stop generating, without losing accuracy?

Running locally means the controller can genuinely *halt decoding mid-stream*,
so the tokens saved are real tokens never generated - not an after-the-fact
estimate over a full completion.

Strategies compared, all on identical prompts and the same model:

  fixed-N        generate a hard budget of N tokens, then read the answer
  early-exit(k)  stream tokens, extract the running answer after each reasoning
                 step, and stop as soon as the same answer survives k
                 consecutive steps
  self-consistency(n)  n independent full samples, majority vote (accuracy
                 ceiling, cost ceiling)

    python3 run_real.py
"""

import argparse
import json
import os
import re
import time
from collections import Counter

import mlx.core as mx
from mlx_lm import load, stream_generate

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_REPO = "mlx-community/Qwen2.5-1.5B-Instruct-4bit"
MODEL_NAME = "Qwen2.5-1.5B-Instruct (4bit)"

# Multi-step problems with verifiable integer answers. The model is asked to
# reason step by step, which is what gives the controller something to watch.
PROBLEMS = [
    ("A store sells pens at 3 for $2. How much do 12 pens cost in dollars?", 8),
    ("Anna is twice as old as Ben. Ben is 3 years older than Cara, who is 7. How old is Anna?", 20),
    ("A tank fills at 8 L/min and drains at 3 L/min. How many minutes to reach 60 L?", 12),
    ("The sum of three consecutive even integers is 78. What is the largest?", 28),
    ("A rectangle's length is 4 more than its width and its perimeter is 40. What is its area?", 96),
    ("A number doubled then decreased by 12 gives 38. What was the number?", 25),
    ("Three people split a bill: one pays half, one pays a third, the last pays the remaining $10. What was the total?", 60),
    ("How many integers from 1 to 100 inclusive are divisible by 3 but not by 5?", 27),
    ("A train covers 120 km at 40 km/h then 180 km at 60 km/h. What is the average speed in km/h?", 50),
    ("Machines A and B make 12 and 18 parts per hour. Together, how many minutes to make 90 parts?", 180),
    ("A shirt is marked up 25% then discounted 20% off the new price. If the final price is $50, what was the original?", 50),
    ("A bag has 4 red and 6 blue marbles. Two are drawn without replacement. What is the probability both are red, as a percentage rounded to the nearest whole number?", 13),
]

# A 1.5B model follows a demonstrated format far more reliably than an
# instruction. Without an ANSWER line after each step there is nothing for the
# controller to watch, so the format is shown rather than described.
# A 1.5B model follows a demonstrated format far better than an instruction.
# The example is anchored to its own visibly different question, because an
# unanchored example ("ANSWER: 15") gets copied verbatim into the real answer.
PROMPT_SUFFIX = (
    "\n\nReason step by step. After EACH step, write a line 'ANSWER: <number>' "
    "with your current best answer to the question above.\n\n"
    "Here is the required format, shown on a DIFFERENT question "
    "('What is 5 plus 7?'):\n"
    "Step 1: 5 plus 7 is 12.\nANSWER: 12\n"
    "Step 2: Checking, 12 minus 7 is 5, so it holds.\nANSWER: 12\n\n"
    "Now answer the question above in that format.")


def chat(tok, text):
    p = tok.apply_chat_template([{"role": "user", "content": text + PROMPT_SUFFIX}],
                                add_generation_prompt=True)
    return p if isinstance(p, str) else tok.decode(p)


# Require a line terminator so a number still being streamed ("ANSWER: 0" on its
# way to "0.6667") is never mistaken for a completed answer.
ANSWER_RE = re.compile(r"ANSWER:\s*(-?\d+(?:\.\d+)?)\s*(?:\n|$)", re.I)


def answers_in(text, closed_only=True):
    """Completed 'ANSWER: n' lines. Mid-stream partial numbers are ignored."""
    if closed_only:
        # drop the final, possibly-incomplete line before matching
        cut = text.rfind("\n")
        text = text[:cut + 1] if cut != -1 else ""
    return [float(m) for m in ANSWER_RE.findall(text)]


def run_fixed(model, tok, prompt, budget):
    """Hard token budget: generate exactly `budget` tokens, then read the answer."""
    t0 = time.perf_counter()
    text, n = "", 0
    for r in stream_generate(model, tok, prompt, max_tokens=budget):
        text += r.text
        n += 1
    a = answers_in(text, closed_only=False)   # generation finished: last line is complete
    return {"tokens": n, "answer": a[-1] if a else None,
            "secs": round(time.perf_counter() - t0, 3)}


def run_early_exit(model, tok, prompt, k, max_tokens):
    """Stream and STOP as soon as the running answer repeats k times.

    This is a genuine early exit: the loop breaks and decoding stops, so the
    remaining tokens are never produced.
    """
    t0 = time.perf_counter()
    text, n = "", 0
    seen = []          # answers observed so far, in order
    stable = 0
    for r in stream_generate(model, tok, prompt, max_tokens=max_tokens):
        text += r.text
        n += 1
        found = answers_in(text)
        if len(found) > len(seen):
            new = found[len(seen):]
            for a in new:
                if seen and a == seen[-1]:
                    stable += 1
                else:
                    stable = 1
                seen.append(a)
            if stable >= k:
                break          # <-- real early exit; nothing further is generated
    if not seen:                       # never stabilised: fall back to the final line
        final = answers_in(text, closed_only=False)
        seen = final[-1:] if final else []
    return {"tokens": n, "answer": seen[-1] if seen else None,
            "secs": round(time.perf_counter() - t0, 3),
            "exited_early": stable >= k, "steps_seen": len(seen)}


def run_self_consistency(model, tok, prompt, n_samples, max_tokens):
    t0 = time.perf_counter()
    votes, total = [], 0
    for _ in range(n_samples):
        r = run_fixed(model, tok, prompt, max_tokens)
        total += r["tokens"]
        if r["answer"] is not None:
            votes.append(r["answer"])
    ans = Counter(votes).most_common(1)[0][0] if votes else None
    return {"tokens": total, "answer": ans,
            "secs": round(time.perf_counter() - t0, 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-tokens", type=int, default=320)
    ap.add_argument("--sc-samples", type=int, default=3)
    args = ap.parse_args()
    MT = args.max_tokens

    print(f"loading {MODEL_REPO} ...")
    model, tok = load(MODEL_REPO)
    run_fixed(model, tok, chat(tok, "What is 1+1?"), 8)   # warm

    strategies = {}

    def record(name, results):
        n = len(results)
        def ok(a, gold):
            return a is not None and abs(a - gold) <= 0.5
        correct = sum(1 for r, gold in results if ok(r["answer"], gold))
        toks = sum(r["tokens"] for r, _ in results)
        secs = sum(r["secs"] for r, _ in results)
        strategies[name] = {
            "accuracy_pct": round(correct / n * 100, 1),
            "avg_tokens": round(toks / n, 1),
            "avg_secs": round(secs / n, 2),
            "total_tokens": toks,
        }
        print(f"  {name:22s} acc {strategies[name]['accuracy_pct']:5.1f}%  "
              f"avg_tokens {strategies[name]['avg_tokens']:6.1f}  "
              f"avg {strategies[name]['avg_secs']:5.2f}s")

    prompts = [(chat(tok, q), gold) for q, gold in PROBLEMS]

    for budget in (80, 160, MT):
        record(f"fixed-{budget}",
               [(run_fixed(model, tok, p, budget), g) for p, g in prompts])

    per_problem = {}
    for k in (2, 3):
        rows = []
        for p, g in prompts:
            r = run_early_exit(model, tok, p, k, MT)
            rows.append((r, g))
        record(f"early-exit-k{k}", rows)
        if k == 3:
            per_problem = [
                {"problem": i + 1, "tokens": r["tokens"],
                 "correct": r["answer"] is not None and abs(r["answer"] - g) <= 0.5,
                 "exited_early": r["exited_early"], "steps": r["steps_seen"]}
                for i, (r, g) in enumerate(rows)]

    record(f"self-consistency-{args.sc_samples}",
           [(run_self_consistency(model, tok, p, args.sc_samples, MT), g)
            for p, g in prompts])

    base = strategies[f"fixed-{MT}"]
    ee = strategies["early-exit-k3"]
    headline = {
        "token_saving_pct": round((1 - ee["avg_tokens"] / base["avg_tokens"]) * 100, 1),
        "accuracy_delta_pts": round(ee["accuracy_pct"] - base["accuracy_pct"], 1),
        "time_saving_pct": round((1 - ee["avg_secs"] / base["avg_secs"]) * 100, 1),
        "baseline": f"fixed-{MT}",
        "early_exit_rate_pct": round(
            sum(1 for r in per_problem if r["exited_early"]) / len(per_problem) * 100, 1),
    }

    data = {
        "data_source": "real local GPU measurements",
        "hardware": "Apple M4, 16 GB unified memory (MLX / Metal)",
        "model": MODEL_NAME,
        "generated_at": time.strftime("%Y-%m-%d %H:%M"),
        "n_problems": len(PROBLEMS), "max_tokens": MT,
        "strategies": strategies, "per_problem": per_problem,
        "headline": headline,
    }
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    with open(os.path.join(HERE, "results", "results.json"), "w") as f:
        json.dump(data, f, indent=2)
    with open(os.path.join(HERE, "dashboard", "data.js"), "w") as f:
        f.write("window.DATA = " + json.dumps(data) + ";\n")
    print(f"\nheadline: {headline}")
    print("wrote results/results.json and dashboard/data.js")


if __name__ == "__main__":
    main()
