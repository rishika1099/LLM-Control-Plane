"""NOTE: this is the SIMULATED runner. It writes to results/simulated.json
and dashboard/data_simulated.js so it can never overwrite the real
measurements produced by run_real.py (results/results.json, dashboard/data.js).
"""
"""Compare structured-output approaches with and without the repair pipeline."""

import json
import os
import random
from collections import Counter

from harness import APPROACH_FAULT_P, repair, sample_output, validate

HERE = os.path.dirname(os.path.abspath(__file__))
N = 3000
MAX_RETRIES = 1


def run(approach, use_repair, seed=13):
    rng = random.Random(seed)
    stats = Counter()
    stage_hits = Counter()
    fault_seen = Counter()
    for _ in range(N):
        raw, fault = sample_output(approach, rng)
        fault_seen[fault] += 1
        obj, stages = (repair(raw) if use_repair else (try_parse(raw), []))
        retries = 0
        while (obj is None or validate(obj)) and retries < MAX_RETRIES:
            retries += 1
            raw, fault2 = sample_output(approach, rng)  # retry is a fresh sample
            obj, stages = (repair(raw) if use_repair else (try_parse(raw), []))
        for s in stages:
            stage_hits[s] += 1
        errs = validate(obj) if obj is not None else ["unparseable"]
        if not errs:
            stats["valid"] += 1
            if retries == 0 and not stages:
                stats["clean_first_try"] += 1
            # dangerous case: validates but semantically wrong (injection zeroed amount)
            if obj.get("amount") == 0:
                stats["semantic_escape"] += 1
        else:
            stats["invalid"] += 1
        if retries:
            stats["retried"] += 1
    return {
        "valid_pct": round(stats["valid"] / N * 100, 1),
        "clean_first_try_pct": round(stats["clean_first_try"] / N * 100, 1),
        "retry_pct": round(stats["retried"] / N * 100, 2),
        "semantic_escape_pct": round(stats["semantic_escape"] / N * 100, 2),
        "stage_hits": dict(stage_hits),
        "faults": dict(fault_seen),
    }


def try_parse(raw):
    try:
        return json.loads(raw)
    except Exception:
        return None


def main():
    approaches = list(APPROACH_FAULT_P)
    results = {}
    for a in approaches:
        results[a] = run(a, use_repair=False)
        results[a + " + repair"] = run(a, use_repair=True, seed=14)

    plain, repaired = results["plain-prompting"], results["plain-prompting + repair"]
    best = max(results, key=lambda k: results[k]["valid_pct"])
    headline = {
        "plain_valid": plain["valid_pct"],
        "plain_repaired_valid": repaired["valid_pct"],
        "best_approach": best,
        "best_valid": results[best]["valid_pct"],
        "escape_note": results["grammar-constrained"]["semantic_escape_pct"],
    }

    data = {"n": N, "approaches": approaches, "results": results, "headline": headline}

    with open(os.path.join(HERE, "results", "simulated.json"), "w") as f:
        json.dump(data, f, indent=2)
    with open(os.path.join(HERE, "dashboard", "data_simulated.js"), "w") as f:
        f.write("window.DATA = " + json.dumps(data) + ";\n")

    for k, v in results.items():
        print(f"{k:30s} valid={v['valid_pct']:5.1f}%  first-try={v['clean_first_try_pct']:5.1f}%  "
              f"escape={v['semantic_escape_pct']}%")
    print(f"headline: {headline}")


if __name__ == "__main__":
    main()
