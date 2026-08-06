"""Self-Consistency Lab against REAL models.

Question: when several independently-sampled reasoning chains agree, how often
are they actually right? We sample N chains per problem at high temperature,
extract each final answer, then measure:

  * accuracy of a single chain vs majority vote
  * empirical accuracy bucketed by agreement level  -> calibration curve
  * expected calibration error (ECE)

Problems are deliberately hard enough to produce genuine disagreement.

    set -a; source ../real-benchmark/keys.env; set +a
    python3 run_real.py --chains 5
"""

import argparse
import os
import re
import sys
from collections import Counter

import realrun

HERE = os.path.dirname(os.path.abspath(__file__))

# Harder multi-step problems: enough difficulty that sampling produces spread.
PROBLEMS = [
    ("A shop sells pencils at 3 for $2 and erasers at 2 for $3. Liam buys 9 pencils "
     "and 4 erasers. How many dollars does he spend? Reply with only the number.", 12),
    ("A tank fills at 8 L/min and drains at 3 L/min. Starting empty, how many minutes "
     "to reach 60 L? Reply with only the number.", 12),
    ("Anna is 3 times as old as Ben. In 6 years she will be twice as old as Ben. "
     "How old is Anna now? Reply with only the number.", 18),
    ("A train travels 120 km at 40 km/h, then 180 km at 60 km/h. What is its average "
     "speed for the whole trip in km/h? Reply with only the number.", 50),
    ("A number is doubled, then 12 is subtracted, giving 38. What was the original "
     "number? Reply with only the number.", 25),
    ("A rectangle's length is 4 more than its width. Its perimeter is 40. What is its "
     "area? Reply with only the number.", 96),
    ("Three people split a bill. The first pays 1/2, the second pays 1/3, and the third "
     "pays the remaining $10. What was the total bill? Reply with only the number.", 60),
    ("A shirt is marked up 25% then discounted 20% from the new price. If the final "
     "price is $50, what was the original price? Reply with only the number.", 50),
    ("How many integers between 1 and 100 inclusive are divisible by 3 but not by 5? "
     "Reply with only the number.", 27),
    ("A bag has 4 red and 6 blue marbles. Two are drawn without replacement. What is "
     "the probability both are red, expressed as a percentage rounded to the nearest "
     "whole number? Reply with only the number.", 13),
    ("Machine A makes 12 parts/hour, machine B makes 18 parts/hour. Working together, "
     "how many minutes to make 90 parts? Reply with only the number.", 180),
    ("The sum of three consecutive even integers is 78. What is the largest? "
     "Reply with only the number.", 28),
]


def final_number(text):
    nums = re.findall(r"-?\d+(?:\.\d+)?", (text or "").replace(",", ""))
    if not nums:
        return None
    v = float(nums[-1])
    return int(v) if v == int(v) else v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=None)
    ap.add_argument("--chains", type=int, default=5)
    args = ap.parse_args()

    models = realrun.models_from_args(args.models)
    if not models:
        print("No API keys found. Source your keys.env first.")
        sys.exit(2)

    prompts = [p for p, _ in PROBLEMS]
    results = {}

    for provider, model in models:
        lab = realrun.label(provider, model)
        print(f"\n=== {lab} === {len(PROBLEMS)} problems x {args.chains} chains")
        # chains[i] = list of answers for problem i
        chains = [[] for _ in PROBLEMS]
        errors = 0
        for c in range(args.chains):
            out = realrun.run_prompts(provider, model, prompts, max_tokens=200,
                                      temperature=1.0)
            for i, (text, err) in enumerate(out):
                if err:
                    errors += 1
                chains[i].append(final_number(text))
            print(f"  chain {c + 1}/{args.chains} done")

        single_correct = 0
        majority_correct = 0
        buckets = {}  # votes_for_top -> [n, correct]
        per_problem = []
        for i, (_p, gold) in enumerate(PROBLEMS):
            answers = [a for a in chains[i] if a is not None]
            if not answers:
                continue
            top, votes = Counter(answers).most_common(1)[0]
            agree = votes / len(answers)
            single_correct += 1 if answers[0] == gold else 0
            majority_correct += 1 if top == gold else 0
            key = f"{votes}/{len(answers)}"
            b = buckets.setdefault(key, {"n": 0, "correct": 0, "agreement": agree})
            b["n"] += 1
            b["correct"] += 1 if top == gold else 0
            per_problem.append({
                "problem": i + 1, "gold": gold, "majority": top,
                "agreement_pct": round(agree * 100),
                "correct": top == gold,
                "distinct_answers": len(set(answers)),
            })

        n = len(per_problem)
        # ECE: |claimed confidence (agreement) - empirical accuracy| weighted by bucket size
        ece = sum(b["n"] * abs(b["agreement"] - b["correct"] / b["n"])
                  for b in buckets.values()) / max(1, n)
        # unanimity check: of problems where all chains agreed, how many were right
        unan = [p for p in per_problem if p["agreement_pct"] == 100]
        results[lab] = {
            "single_chain_pct": round(single_correct / n * 100, 1),
            "majority_vote_pct": round(majority_correct / n * 100, 1),
            "gain_pts": round((majority_correct - single_correct) / n * 100, 1),
            "ece_pct": round(ece * 100, 1),
            "unanimous_n": len(unan),
            "unanimous_correct_pct": round(
                sum(1 for p in unan if p["correct"]) / len(unan) * 100, 1) if unan else None,
            "buckets": {k: {"n": v["n"],
                            "agreement_pct": round(v["agreement"] * 100, 1),
                            "accuracy_pct": round(v["correct"] / v["n"] * 100, 1)}
                        for k, v in sorted(buckets.items())},
            "per_problem": per_problem,
            "errors": errors,
        }
        r = results[lab]
        print(f"  single {r['single_chain_pct']}% -> majority {r['majority_vote_pct']}% "
              f"(+{r['gain_pts']})  ECE {r['ece_pct']}%  "
              f"unanimous-correct {r['unanimous_correct_pct']}%")

    data = {"data_source": "real API calls", "n_problems": len(PROBLEMS),
            "chains": args.chains, "models": list(results), "results": results}
    realrun.save(HERE, data)
    print("\nwrote results/results.json and dashboard/data.js")


if __name__ == "__main__":
    main()
