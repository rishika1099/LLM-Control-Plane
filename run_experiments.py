"""NOTE: this is the SIMULATED runner. It writes to results/simulated.json
and dashboard/data_simulated.js so it can never overwrite the real
measurements produced by run_real.py (results/results.json, dashboard/data.js).
"""
"""Minimize three seeded failure cases and report reductions."""

import json
import os

from minimizer import make_cases, minimize

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    out = []
    for name, segments, fails_fn in make_cases():
        orig_tokens = sum(s.tokens for s in segments)
        res = minimize(segments, fails_fn)
        minimal = res["minimal"]
        min_tokens = sum(s.tokens for s in minimal)
        out.append({
            "case": name,
            "orig_segments": len(segments),
            "orig_tokens": orig_tokens,
            "min_segments": len(minimal),
            "min_tokens": min_tokens,
            "reduction_pct": round((1 - min_tokens / orig_tokens) * 100, 1),
            "oracle_calls": res["calls"],
            "trigger": [{"role": s.role, "text": s.text[:90]} for s in minimal],
        })

    avg_red = round(sum(c["reduction_pct"] for c in out) / len(out), 1)
    headline = {
        "avg_reduction_pct": avg_red,
        "max_reduction_pct": max(c["reduction_pct"] for c in out),
        "avg_oracle_calls": round(sum(c["oracle_calls"] for c in out) / len(out), 0),
    }

    data = {"cases": out, "headline": headline}

    with open(os.path.join(HERE, "results", "simulated.json"), "w") as f:
        json.dump(data, f, indent=2)
    with open(os.path.join(HERE, "dashboard", "data_simulated.js"), "w") as f:
        f.write("window.DATA = " + json.dumps(data) + ";\n")

    for c in out:
        print(f"{c['case']:22s} {c['orig_tokens']:5d} -> {c['min_tokens']:4d} tokens "
              f"({c['reduction_pct']}%)  {c['oracle_calls']} oracle calls")
        for t in c["trigger"]:
            print(f"    [{t['role']}] {t['text']}")
    print(f"headline: {headline}")


if __name__ == "__main__":
    main()
