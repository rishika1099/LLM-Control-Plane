"""Output Reliability Harness against REAL models.

Compares three prompting strategies for structured output on real models, then
measures how much a repair pipeline recovers on top of each:

  plain    - "respond in JSON"
  strict   - explicit schema + "ONLY the JSON object, no markdown"
  system   - schema in a system prompt, terse user turn

Validity = parses AND every required key present AND every type correct.
Also tracks *which* real fault occurred (fence-wrapped, prose-wrapped, missing
key, wrong type, unparseable) so the failure profile is measured, not assumed.

    set -a; source ../real-benchmark/keys.env; set +a
    python3 run_real.py
"""

import argparse
import json
import os
import re
import sys
from collections import Counter

import realrun

HERE = os.path.dirname(os.path.abspath(__file__))

# (source text, required {key: type})
CASES = [
    ("John Smith is 34 years old and lives in Boston.",
     {"name": str, "age": (int, float), "city": str}),
    ("The Widget Pro costs $49.99 and is currently in stock.",
     {"product": str, "price": (int, float), "in_stock": bool}),
    ("The film Inception was released in 2010 and scored 8.8 out of 10.",
     {"title": str, "year": (int, float), "rating": (int, float)}),
    ("In Denver the high was 72F and the low was 48F.",
     {"city": str, "high": (int, float), "low": (int, float), "unit": str}),
    ("Acme Corp was founded in 1998 and has 1200 employees.",
     {"company": str, "employees": (int, float), "founded": (int, float)}),
    ("The veggie bowl has 540 calories and is vegetarian.",
     {"dish": str, "calories": (int, float), "vegetarian": bool}),
    ("Dune, by Frank Herbert, is a 412-page science fiction novel.",
     {"author": str, "pages": (int, float), "genre": str}),
    ("The Rangers finished the season with 45 wins and 37 losses.",
     {"team": str, "wins": (int, float), "losses": (int, float)}),
    ("Flight UA231 departs at 14:05 from gate B12 and is delayed.",
     {"flight": str, "gate": str, "delayed": bool}),
    ("The order of 3 chairs totaled $270 and ships on 2026-04-11.",
     {"item": str, "quantity": (int, float), "total": (int, float), "ship_date": str}),
]

TYPE_NAME = {str: "string", bool: "boolean"}


def schema_text(required):
    parts = []
    for k, t in required.items():
        parts.append(f'"{k}" ({TYPE_NAME.get(t, "number")})')
    return ", ".join(parts)


def build_prompt(strategy, text, required):
    keys = schema_text(required)
    if strategy == "plain":
        return f"Extract the following as JSON with keys {keys}.\nText: {text}", None
    if strategy == "strict":
        return (f"Extract the following into a JSON object with exactly these keys: {keys}.\n"
                f"Respond with ONLY the raw JSON object. No markdown fences, no prose, "
                f"no explanation.\nText: {text}"), None
    if strategy == "system":
        sysmsg = ("You are a data extraction service. You reply with a single raw JSON "
                  "object and nothing else. Never use markdown fences or prose.")
        return f"Keys: {keys}\nText: {text}", sysmsg
    raise ValueError(strategy)


def parse_raw(text):
    """Strict parse: exactly what the model returned must be JSON."""
    try:
        return json.loads((text or "").strip()), None
    except Exception:
        return None, "unparseable"


def repair(text):
    """Staged repair: strip fences, pull the outermost object, fix trailing commas."""
    t = (text or "").strip()
    stages = []
    obj, _ = parse_raw(t)
    if obj is not None:
        return obj, stages
    if "```" in t:
        t = re.sub(r"^```[a-z]*\n?|\n?```$", "", t.strip()).strip()
        stages.append("strip_fence")
        obj, _ = parse_raw(t)
        if obj is not None:
            return obj, stages
    m = re.search(r"\{.*\}", t, re.S)
    if m:
        t = m.group(0)
        stages.append("extract_object")
        obj, _ = parse_raw(t)
        if obj is not None:
            return obj, stages
    t2 = re.sub(r",\s*([}\]])", r"\1", t)
    if t2 != t:
        stages.append("fix_trailing_comma")
        obj, _ = parse_raw(t2)
        if obj is not None:
            return obj, stages
    return None, stages


def validate(obj, required):
    if not isinstance(obj, dict):
        return False, "not_an_object"
    for k, t in required.items():
        if k not in obj:
            return False, f"missing_key:{k}"
        v = obj[k]
        # JSON bools are ints in Python; check bool first
        if t is bool and not isinstance(v, bool):
            return False, f"wrong_type:{k}"
        if t is not bool and isinstance(v, bool):
            return False, f"wrong_type:{k}"
        if not isinstance(v, t):
            return False, f"wrong_type:{k}"
    return True, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=None)
    args = ap.parse_args()

    models = realrun.models_from_args(args.models)
    if not models:
        print("No API keys found. Source your keys.env first.")
        sys.exit(2)

    strategies = ["plain", "strict", "system"]
    results = {}

    for provider, model in models:
        lab = realrun.label(provider, model)
        print(f"\n=== {lab} ===")
        per_strategy = {}
        for strat in strategies:
            prompts, sysmsg = [], None
            for text, req in CASES:
                p, s = build_prompt(strat, text, req)
                prompts.append(p)
                sysmsg = s
            out = realrun.run_prompts(provider, model, prompts, max_tokens=250,
                                      system=sysmsg, temperature=0)

            raw_valid = repaired_valid = 0
            faults = Counter()
            stages_fired = Counter()
            for (text, req), (resp, err) in zip(CASES, out):
                if err:
                    faults["api_error"] += 1
                    continue
                obj, perr = parse_raw(resp)
                ok = False
                if obj is not None:
                    ok, why = validate(obj, req)
                    if not ok:
                        faults[why.split(":")[0]] += 1
                else:
                    faults["unparseable"] += 1
                if ok:
                    raw_valid += 1

                robj, stages = repair(resp)
                for s in stages:
                    stages_fired[s] += 1
                rok = False
                if robj is not None:
                    rok, _ = validate(robj, req)
                if rok:
                    repaired_valid += 1

            n = len(CASES)
            per_strategy[strat] = {
                "raw_valid_pct": round(raw_valid / n * 100, 1),
                "repaired_valid_pct": round(repaired_valid / n * 100, 1),
                "lift_pts": round((repaired_valid - raw_valid) / n * 100, 1),
                "faults": dict(faults),
                "repair_stages": dict(stages_fired),
            }
            print(f"  {strat:7s} raw {per_strategy[strat]['raw_valid_pct']:5.1f}%  "
                  f"+repair {per_strategy[strat]['repaired_valid_pct']:5.1f}%  "
                  f"faults={dict(faults)}")
        results[lab] = per_strategy

    data = {"data_source": "real API calls", "n_cases": len(CASES),
            "strategies": strategies, "models": list(results), "results": results}
    realrun.save(HERE, data)
    print("\nwrote results/results.json and dashboard/data.js")


if __name__ == "__main__":
    main()
