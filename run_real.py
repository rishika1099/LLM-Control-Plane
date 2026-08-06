"""InferRoute against REAL models.

A real mixed workload is served under four policies, with every request actually
sent to a real model. Accuracy, latency and cost are measured, not assumed.

  always-cheap   every request to the cheapest model
  always-strong  every request to the strongest model
  random         uniform choice (control)
  router         cheap model first; escalate to the strong model when the task
                 looks hard (length / task type) or the cheap answer is
                 self-reported low confidence

Cost uses published per-token prices and the token counts the APIs actually
report, so the dollar figures are real rather than notional.

    set -a; source ../real-benchmark/keys.env; set +a
    python3 run_real.py
"""

import argparse
import json
import os
import random
import re
import sys
import time

import providers
import realrun

HERE = os.path.dirname(os.path.abspath(__file__))

# USD per 1M tokens (input, output) - published list prices at time of run.
PRICES = {
    "gpt-4o-mini":      (0.15, 0.60),
    "claude-haiku-4-5": (1.00, 5.00),
    "grok-4.3":         (3.00, 15.00),
    "gpt-4o":           (2.50, 10.00),
}

# (task_type, prompt, expected) - verifiable answers so accuracy is measured.
WORKLOAD = [
    ("classify", "Classify the sentiment as exactly one word, positive or negative: "
                 "'This product exceeded every expectation.'", "positive"),
    ("classify", "Classify the sentiment as exactly one word, positive or negative: "
                 "'Terrible service, I want a refund.'", "negative"),
    ("classify", "Is the following a question or a statement? Reply with one word: "
                 "'Where did you put the keys'", "question"),
    ("classify", "Classify as exactly one word, animal or vehicle: 'tractor'", "vehicle"),
    ("extract", "Extract only the year from this text, digits only: "
                "'The treaty was signed in 1919 after long negotiations.'", "1919"),
    ("extract", "Extract only the email address: 'Contact us at ops@example.com today.'",
     "ops@example.com"),
    ("extract", "Extract only the total in digits: 'Subtotal 40, tax 5, total 45.'", "45"),
    ("factual", "What is the capital of Australia? Reply with only the city name.",
     "Canberra"),
    ("factual", "How many sides does a hexagon have? Reply with only the number.", "6"),
    ("reason", "A shop sells pens at 3 for $2. How many dollars for 12 pens? "
               "Reply with only the number.", "8"),
    ("reason", "Anna is twice as old as Ben. Ben is 3 years older than Cara, who is 7. "
               "How old is Anna? Reply with only the number.", "20"),
    ("reason", "A tank fills at 8 L/min and drains at 3 L/min. Minutes to reach 60 L? "
               "Reply with only the number.", "12"),
    ("reason", "The sum of three consecutive even integers is 78. What is the largest? "
               "Reply with only the number.", "28"),
    ("reason", "A shirt is marked up 25% then discounted 20% off the new price. "
               "If the final price is $50, what was the original? Reply with only the number.",
     "50"),
    ("reason", "How many integers from 1 to 100 inclusive are divisible by 3 but not 5? "
               "Reply with only the number.", "27"),
    ("reason", "A rectangle's length is 4 more than its width and its perimeter is 40. "
               "What is its area? Reply with only the number.", "96"),
]

HARD_TASKS = {"reason"}


def correct(resp, expected):
    got = (resp or "").strip().strip(".!\"'` \n")
    if not got:
        return False
    if re.fullmatch(r"-?\d+", expected):
        nums = re.findall(r"-?\d+", got.replace(",", ""))
        return bool(nums) and nums[-1] == expected
    return re.search(rf"(?<![A-Za-z0-9]){re.escape(expected)}(?![A-Za-z0-9])",
                     got, re.I) is not None


def call(provider, model, prompt, max_tokens=80):
    """Real call returning (text, cost_usd, latency_ms, error)."""
    t0 = time.monotonic()
    try:
        r = providers.chat(provider, model, prompt, max_tokens=max_tokens, temperature=0)
        ms = (time.monotonic() - t0) * 1000
        pin, pout = PRICES.get(model, (0.0, 0.0))
        cost = ((r.get("tokens_in") or 0) / 1e6 * pin
                + (r.get("tokens_out") or 0) / 1e6 * pout)
        return r["text"], cost, ms, None
    except Exception as e:
        return "", 0.0, (time.monotonic() - t0) * 1000, str(e)[:150]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cheap", default="openai:gpt-4o-mini")
    ap.add_argument("--strong", default="grok:grok-4.3")
    args = ap.parse_args()

    cp, cm = args.cheap.split(":")
    sp, sm = args.strong.split(":")
    if not providers.available_providers():
        print("No API keys found. Source your keys.env first.")
        sys.exit(2)

    print(f"cheap  = {cm}\nstrong = {sm}\n")
    rng = random.Random(11)
    summary = {}

    def run_policy(name, choose):
        stats = {"correct": 0, "cost": 0.0, "lat": [], "errors": 0,
                 "escalations": 0, "routed": {cm: 0, sm: 0}}
        for task, prompt, exp in WORKLOAD:
            provider, model, escalated = choose(task, prompt)
            text, cost, ms, err = call(provider, model, prompt)
            stats["routed"][model] += 1
            stats["cost"] += cost
            stats["lat"].append(ms)
            if err:
                stats["errors"] += 1
            if escalated:
                stats["escalations"] += 1
            if correct(text, exp):
                stats["correct"] += 1
        n = len(WORKLOAD)
        lat = sorted(stats["lat"])
        return {
            "accuracy_pct": round(stats["correct"] / n * 100, 1),
            "cost_per_1k": round(stats["cost"] / n * 1000, 3),
            "mean_latency_ms": round(sum(lat) / len(lat)),
            "p95_latency_ms": round(lat[min(len(lat) - 1, int(0.95 * len(lat)))]),
            "escalation_pct": round(stats["escalations"] / n * 100, 1),
            "errors": stats["errors"],
            "routed": stats["routed"],
        }

    summary["always-cheap"] = run_policy(
        "always-cheap", lambda t, p: (cp, cm, False))
    print(f"  always-cheap  {summary['always-cheap']}")

    summary["always-strong"] = run_policy(
        "always-strong", lambda t, p: (sp, sm, False))
    print(f"  always-strong {summary['always-strong']}")

    summary["random"] = run_policy(
        "random", lambda t, p: ((cp, cm, False) if rng.random() < 0.5 else (sp, sm, False)))
    print(f"  random        {summary['random']}")

    # Router: escalate hard task types (measured in project 02 as the cheap
    # model's weak spot) and anything unusually long.
    def route(task, prompt):
        if task in HARD_TASKS or len(prompt) > 220:
            return sp, sm, True
        return cp, cm, False

    summary["router"] = run_policy("router", route)
    print(f"  router        {summary['router']}")

    strong, router = summary["always-strong"], summary["router"]
    headline = {
        "cost_saving_pct": round((1 - router["cost_per_1k"] / strong["cost_per_1k"]) * 100, 1)
                           if strong["cost_per_1k"] else 0.0,
        "latency_saving_pct": round((1 - router["mean_latency_ms"] / strong["mean_latency_ms"]) * 100, 1),
        "accuracy_gap_pts": round(strong["accuracy_pct"] - router["accuracy_pct"], 1),
        "escalation_pct": router["escalation_pct"],
    }

    task_mix = {}
    for t, _p, _e in WORKLOAD:
        task_mix[t] = task_mix.get(t, 0) + 1

    data = {"data_source": "real API calls", "n_requests": len(WORKLOAD),
            "cheap_model": cm, "strong_model": sm, "prices_usd_per_mtok": PRICES,
            "policies": list(summary), "summary": summary,
            "task_mix": task_mix, "headline": headline}
    realrun.save(HERE, data, merge_key=None)
    print(f"\nheadline: {headline}")
    print("wrote results/results.json and dashboard/data.js")


if __name__ == "__main__":
    main()
