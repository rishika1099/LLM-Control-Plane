"""NOTE: SIMULATED runner. Writes results/simulated.json and
dashboard/data_simulated.js so it cannot overwrite the real local-GPU
measurements produced by run_real.py.
"""
"""TokenBudget: early-exit reasoning controller vs fixed budgets and self-consistency."""

import json
import os
import random
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
N_PROBLEMS = 800
TOKENS_PER_STEP = 55  # avg chain-of-thought tokens per reasoning step
MAX_STEPS = 20        # ~1100 tokens


# ---------------------------------------------------------------- trace model

def make_trace(difficulty, rng):
    """Simulate one reasoning chain as a list of per-step observations.

    The model 'converges' to a final candidate after a difficulty-dependent
    number of steps. Harder problems converge later, more often to a wrong
    answer, and oscillate more before settling.
    """
    converge_step = min(MAX_STEPS, max(1, int(rng.gauss(2 + difficulty * 10, 2))))
    p_correct = 0.92 - 0.55 * difficulty
    final_ok = rng.random() < p_correct
    final_answer = "A" if final_ok else rng.choice(["B", "C", "D"])
    steps = []
    for s in range(MAX_STEPS):
        if s < converge_step:
            ans = rng.choice(["A", "B", "C", "D"])
            entropy = rng.uniform(0.55, 1.0)
        else:
            # small chance of a late flip on hard problems
            if difficulty > 0.6 and rng.random() < 0.06:
                ans = rng.choice(["A", "B", "C", "D"])
            else:
                ans = final_answer
            entropy = max(0.05, rng.gauss(0.22, 0.08))
        steps.append({"answer": ans, "entropy": entropy})
    return {"steps": steps, "correct_answer": "A", "final": final_answer}


# ---------------------------------------------------------------- strategies

def run_fixed(trace, budget_tokens):
    n = max(1, min(MAX_STEPS, budget_tokens // TOKENS_PER_STEP))
    ans = trace["steps"][n - 1]["answer"]
    return ans, n * TOKENS_PER_STEP


def run_early_exit(trace, k, entropy_max=0.35):
    stable = 1
    prev = trace["steps"][0]["answer"]
    for i, st in enumerate(trace["steps"][1:], start=2):
        if st["answer"] == prev and st["entropy"] <= entropy_max:
            stable += 1
        else:
            stable = 1
        prev = st["answer"]
        if stable >= k:
            return prev, i * TOKENS_PER_STEP, True
    return prev, MAX_STEPS * TOKENS_PER_STEP, False


def run_self_consistency(problem_difficulty, rng, n=5):
    answers, tokens = [], 0
    for _ in range(n):
        t = make_trace(problem_difficulty, rng)
        a, used = run_fixed(t, MAX_STEPS * TOKENS_PER_STEP)
        answers.append(a)
        tokens += used
    vote = Counter(answers).most_common(1)[0][0]
    return vote, tokens


def run_adaptive(trace, difficulty, rng):
    ans, tokens, exited = run_early_exit(trace, k=3)
    # escalate when the chain never stabilized OR stabilized late, an
    # observable proxy for a hard problem
    if exited and tokens <= 9 * TOKENS_PER_STEP:
        return ans, tokens
    vote, extra = run_self_consistency(difficulty, rng, n=5)
    return vote, tokens + extra


# ---------------------------------------------------------------- experiment

def main():
    rng = random.Random(21)
    problems = [{"difficulty": rng.random()} for _ in range(N_PROBLEMS)]
    traces = [make_trace(p["difficulty"], rng) for p in problems]

    strategies = {}

    def record(name, results):
        correct = sum(1 for a, _ in results if a == "A")
        toks = sum(t for _, t in results)
        strategies[name] = {
            "accuracy_pct": round(correct / N_PROBLEMS * 100, 1),
            "avg_tokens": round(toks / N_PROBLEMS, 0),
        }

    for budget in [256, 512, 1024]:
        record(f"fixed-{budget}", [run_fixed(t, budget) for t in traces])
    for k in [2, 3]:
        record(f"early-exit-k{k}", [run_early_exit(t, k)[:2] for t in traces])
    sc_rng = random.Random(22)
    record("self-consistency-5",
           [run_self_consistency(p["difficulty"], sc_rng) for p in problems])
    ad_rng = random.Random(23)
    record("adaptive",
           [run_adaptive(t, p["difficulty"], ad_rng) for t, p in zip(traces, problems)])

    # accuracy vs tokens by difficulty bucket for the two headline strategies
    buckets = ["0-0.25", "0.25-0.5", "0.5-0.75", "0.75-1.0"]
    by_diff = {"buckets": buckets, "fixed-1024": [], "early-exit-k3": [], "adaptive": []}
    for lo in [0.0, 0.25, 0.5, 0.75]:
        idx = [i for i, p in enumerate(problems) if lo <= p["difficulty"] < lo + 0.25]
        for name, fn in [("fixed-1024", lambda i: run_fixed(traces[i], 1024)),
                         ("early-exit-k3", lambda i: run_early_exit(traces[i], 3)[:2]),
                         ("adaptive", lambda i: run_adaptive(traces[i], problems[i]["difficulty"], random.Random(24 + i)))]:
            rs = [fn(i) for i in idx]
            by_diff[name].append(round(sum(1 for a, _ in rs if a == "A") / len(rs) * 100, 1))

    base = strategies["fixed-1024"]
    ee = strategies["early-exit-k3"]
    headline = {
        "token_saving_pct": round((1 - ee["avg_tokens"] / base["avg_tokens"]) * 100, 1),
        "accuracy_delta_pts": round(ee["accuracy_pct"] - base["accuracy_pct"], 1),
        "adaptive_acc": strategies["adaptive"]["accuracy_pct"],
        "sc_acc": strategies["self-consistency-5"]["accuracy_pct"],
        "adaptive_vs_sc_token_pct": round(
            strategies["adaptive"]["avg_tokens"] / strategies["self-consistency-5"]["avg_tokens"] * 100, 1),
    }

    data = {"n_problems": N_PROBLEMS, "strategies": strategies,
            "by_difficulty": by_diff, "headline": headline}

    with open(os.path.join(HERE, "results", "simulated.json"), "w") as f:
        json.dump(data, f, indent=2)
    with open(os.path.join(HERE, "dashboard", "data_simulated.js"), "w") as f:
        f.write("window.DATA = " + json.dumps(data) + ";\n")

    for k, v in strategies.items():
        print(f"{k:20s} acc={v['accuracy_pct']:5.1f}%  avg_tokens={v['avg_tokens']:6.0f}")
    print(f"headline: {headline}")


if __name__ == "__main__":
    main()
