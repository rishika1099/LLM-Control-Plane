"""Real cross-model benchmark: reasoning accuracy, latency/throughput, and
structured-output validity against OpenAI, Claude, Gemini, and Grok.

Runs only the models you have keys for. Reads keys from the environment (source
keys.env first). Writes results/results.json and dashboard/data.js.

Usage:
    set -a; source keys.env; set +a
    python3 bench_real.py                       # every provider with a key set
    python3 bench_real.py --models "anthropic:claude-sonnet-5,openai:gpt-4o"
"""

import argparse
import json
import os
import re
import time

import providers
from questions import LATENCY, REASONING, STRUCTURED

HERE = os.path.dirname(os.path.abspath(__file__))


def extract_int(text):
    nums = re.findall(r"-?\d+", text.replace(",", ""))
    return int(nums[-1]) if nums else None


def parse_json(text):
    t = text.strip()
    t = re.sub(r"^```[a-z]*\n?", "", t)
    t = re.sub(r"\n?```$", "", t).strip()
    # grab the outermost object if the model wrapped it in prose
    m = re.search(r"\{.*\}", t, re.S)
    if m:
        t = m.group(0)
    try:
        return json.loads(t)
    except Exception:
        return None


def validate(obj, required):
    if not isinstance(obj, dict):
        return False
    for k, typ in required.items():
        if k not in obj or not isinstance(obj[k], typ):
            return False
    return True


def run_reasoning(provider, model):
    correct, total, errors = 0, 0, 0
    for prompt, answer in REASONING:
        total += 1
        try:
            out = providers.chat(provider, model, prompt, max_tokens=64)["text"]
            if extract_int(out) == answer:
                correct += 1
        except Exception as e:
            errors += 1
            print(f"    reasoning error: {str(e)[:80]}")
    return {"accuracy_pct": round(correct / total * 100, 1),
            "correct": correct, "total": total, "errors": errors}


def run_structured(provider, model):
    valid, total, errors = 0, 0, 0
    for case in STRUCTURED:
        total += 1
        try:
            out = providers.chat(provider, model, case["prompt"], max_tokens=200)["text"]
            if validate(parse_json(out), case["required"]):
                valid += 1
        except Exception as e:
            errors += 1
            print(f"    structured error: {str(e)[:80]}")
    return {"valid_pct": round(valid / total * 100, 1),
            "valid": valid, "total": total, "errors": errors}


def run_latency(provider, model):
    ttfts, totals, tps = [], [], []
    for prompt in LATENCY:
        try:
            t0 = time.monotonic()
            first_at, chunks, text = None, 0, ""
            for chunk, ts in providers.stream_chat(provider, model, prompt, max_tokens=160):
                if first_at is None:
                    first_at = ts
                text += chunk
                chunks += 1
            end = time.monotonic()
            total_s = end - t0
            if first_at is not None:
                ttfts.append((first_at - t0) * 1000)
            totals.append(total_s * 1000)
            out_toks = max(1, len(text) // 4)
            tps.append(out_toks / total_s)
        except Exception as e:
            print(f"    latency error: {str(e)[:80]}")
    avg = lambda xs: round(sum(xs) / len(xs), 1) if xs else None
    return {"ttft_ms": avg(ttfts), "total_ms": avg(totals),
            "tokens_per_s": round(sum(tps) / len(tps), 1) if tps else None}


def parse_models(arg):
    if arg:
        pairs = []
        for spec in arg.split(","):
            prov, _, model = spec.strip().partition(":")
            pairs.append((prov, model or None))
        return pairs
    return [(p, None) for p in providers.available_providers()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=None,
                    help='comma list like "anthropic:claude-sonnet-5,openai:gpt-4o"')
    args = ap.parse_args()

    models = parse_models(args.models or os.environ.get("BENCH_MODELS"))
    if not models:
        print("No API keys found. Set at least one of OPENAI_API_KEY, "
              "ANTHROPIC_API_KEY, GEMINI_API_KEY, XAI_API_KEY (source keys.env).")
        return

    results = {}
    for provider, model in models:
        label = f"{provider}:{model or providers.DEFAULT_MODELS.get(provider, '?')}"
        print(f"\n=== {label} ===")
        try:
            print("  reasoning...")
            reasoning = run_reasoning(provider, model)
            print(f"    accuracy {reasoning['accuracy_pct']}%")
            print("  structured output...")
            structured = run_structured(provider, model)
            print(f"    valid {structured['valid_pct']}%")
            print("  latency...")
            latency = run_latency(provider, model)
            print(f"    ttft {latency['ttft_ms']}ms  tps {latency['tokens_per_s']}")
            results[label] = {"reasoning": reasoning, "structured": structured,
                              "latency": latency}
        except Exception as e:
            print(f"  provider failed: {e}")

    # Merge with any prior run so re-running one provider keeps the others.
    prior = {}
    prev_path = os.path.join(HERE, "results", "results.json")
    if os.path.exists(prev_path):
        try:
            prior = json.load(open(prev_path)).get("results", {})
        except Exception:
            prior = {}
    merged = {**prior, **results}

    data = {
        "data_source": "real API calls",
        "generated_at": time.strftime("%Y-%m-%d %H:%M"),
        "models": list(merged),
        "results": merged,
        "counts": {"reasoning": len(REASONING), "structured": len(STRUCTURED),
                   "latency_prompts": len(LATENCY)},
    }
    with open(os.path.join(HERE, "results", "results.json"), "w") as f:
        json.dump(data, f, indent=2)
    with open(os.path.join(HERE, "dashboard", "data.js"), "w") as f:
        f.write("window.DATA = " + json.dumps(data) + ";\n")

    print(f"\nWrote results for {len(results)} model(s). Open dashboard/index.html")


if __name__ == "__main__":
    main()
