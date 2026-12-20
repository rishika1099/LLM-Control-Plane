"""LLM Inference Profiler - REAL measurements on Apple Silicon via MLX.

This is the local-GPU counterpart to the simulated analytical model. Everything
here is measured on the machine it runs on:

  * TTFT, inter-token latency, decode throughput   (wall clock, streamed)
  * prefill vs decode split                        (prompt_tps / generation_tps)
  * peak GPU memory per precision                  (mx.get_peak_memory)
  * quantization sweep: bf16 vs 8-bit vs 4-bit     (real quantized weights)
  * TTFT vs prompt length                          (real prefill scaling)
  * KV cache ON vs OFF                             (see note below)

KV-cache-off is measured honestly rather than simulated: decoding N tokens
without a cache means re-running the forward pass over the whole sequence at
every step, so we time a real forward pass at each growing sequence length and
sum them. That is the same computation a cacheless decoder performs.

    python3 run_real.py                    # all three precisions
    python3 run_real.py --quick            # fewer points, faster
"""

import argparse
import gc
import json
import os
import time

import mlx.core as mx
from mlx_lm import load, stream_generate

HERE = os.path.dirname(os.path.abspath(__file__))

MODELS = {
    "bf16": "mlx-community/Qwen2.5-1.5B-Instruct-bf16",
    "8bit": "mlx-community/Qwen2.5-1.5B-Instruct-8bit",
    "4bit": "mlx-community/Qwen2.5-1.5B-Instruct-4bit",
}
BASE_MODEL = "Qwen2.5-1.5B-Instruct"


# Verifiable questions used to measure whether quantization actually costs
# accuracy. Two slices, because quantization is widely reported to hurt
# arithmetic more than recall. The arithmetic slice is deliberately hard
# enough that a 1.5B model does not saturate it - an easy set scores 100%
# everywhere and cannot detect degradation at all.
QUALITY = {
    "arithmetic": [
        ("What is 47 * 63? Reply with only the number.", "2961"),
        ("What is 1234 + 5678? Reply with only the number.", "6912"),
        ("What is 17 * 19? Reply with only the number.", "323"),
        ("What is 256 / 8? Reply with only the number.", "32"),
        ("What is 15% of 340? Reply with only the number.", "51"),
        ("What is the sum of the first 12 positive integers? Reply with only the number.", "78"),
        ("A train goes 90 km in 1.5 hours. Speed in km/h? Reply with only the number.", "60"),
        ("Three consecutive even integers sum to 48. What is the largest? Reply with only the number.", "18"),
        ("What is 84 / 7? Reply with only the number.", "12"),
        ("What is 23 * 11? Reply with only the number.", "253"),
        ("A shirt costs $80 with 35% off. Final price? Reply with only the number.", "52"),
        ("What is 9 cubed? Reply with only the number.", "729"),
        ("What is 1000 - 473? Reply with only the number.", "527"),
        ("If 5 pens cost $12.50, what does one cost? Reply with only the number.", "2.5"),
        ("What is 144 + 256? Reply with only the number.", "400"),
        ("What is 13 * 13? Reply with only the number.", "169"),
    ],
    "recall": [
        ("What is the capital of France? Reply with only the city name.", "Paris"),
        ("What is the capital of Japan? Reply with only the city name.", "Tokyo"),
        ("How many days are in a leap year? Reply with only the number.", "366"),
        ("What colour do you get mixing red and white? Reply with one word.", "pink"),
        ("How many continents are there? Reply with only the number.", "7"),
        ("What is the chemical symbol for gold? Reply with only the symbol.", "Au"),
        ("How many sides does a triangle have? Reply with only the number.", "3"),
        ("What planet is known as the Red Planet? Reply with only the name.", "Mars"),
    ],
}


def answer_matches(text, expected):
    import re
    got = (text or "").strip().strip(".!\"'` \n")
    if re.fullmatch(r"-?\d+", expected):
        nums = re.findall(r"-?\d+", got.replace(",", ""))
        return bool(nums) and nums[0] == expected
    return re.search(rf"(?<![A-Za-z0-9]){re.escape(expected)}(?![A-Za-z0-9])",
                     got, re.I) is not None


def measure_quality(model, tok):
    """Run the verifiable question set; returns accuracy per slice."""
    from mlx_lm import generate as mlx_generate
    out = {}
    for slice_name, items in QUALITY.items():
        hits = 0
        for q, exp in items:
            msgs = [{"role": "user", "content": q}]
            prompt = tok.apply_chat_template(msgs, add_generation_prompt=True) \
                if hasattr(tok, "apply_chat_template") else q
            if not isinstance(prompt, str):
                prompt = tok.decode(prompt)
            resp = mlx_generate(model, tok, prompt=prompt, max_tokens=24, verbose=False)
            if answer_matches(resp, exp):
                hits += 1
        out[slice_name] = round(hits / len(items) * 100, 1)
    return out


def filler(n_tokens):
    """A prompt of roughly n_tokens."""
    unit = "The quarterly report reviewed regional logistics and staffing. "
    return unit * max(1, n_tokens // 12)


def profile_generation(model, tok, prompt, max_tokens):
    """Stream a generation, measuring real TTFT and inter-token latencies."""
    mx.reset_peak_memory()
    t0 = time.perf_counter()
    ttft = None
    stamps = []
    last = None
    for r in stream_generate(model, tok, prompt, max_tokens=max_tokens):
        now = time.perf_counter()
        if ttft is None:
            ttft = (now - t0) * 1000
        stamps.append(now)
        last = r
    total_s = time.perf_counter() - t0
    # inter-token latency = gaps between successive token arrivals
    itls = [(stamps[i] - stamps[i - 1]) * 1000 for i in range(1, len(stamps))]
    return {
        "ttft_ms": round(ttft, 1) if ttft else None,
        "itl_ms": round(sum(itls) / len(itls), 2) if itls else None,
        "total_ms": round(total_s * 1000, 1),
        "gen_tokens": last.generation_tokens if last else 0,
        "prompt_tokens": last.prompt_tokens if last else 0,
        "prompt_tps": round(last.prompt_tps, 1) if last else None,
        "generation_tps": round(last.generation_tps, 1) if last else None,
        "peak_memory_gb": round(last.peak_memory, 3) if last else None,
    }


def time_forward(model, tok, prompt):
    """Time one real forward pass (prefill) over a prompt."""
    ids = mx.array(tok.encode(prompt))[None]
    mx.eval(ids)
    t0 = time.perf_counter()
    out = model(ids)
    mx.eval(out)
    return (time.perf_counter() - t0) * 1000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--gen-tokens", type=int, default=96)
    args = ap.parse_args()

    ctx_lengths = [128, 256, 512, 1024] if args.quick else [128, 256, 512, 1024, 2048]
    kv_steps = 24 if args.quick else 48

    precision = {}
    quality = {}
    ctx_sweep = {"context": ctx_lengths, "ttft_ms": {}, "peak_memory_gb": {}}
    kv = None

    for prec, repo in MODELS.items():
        print(f"\n=== {prec} ({repo}) ===")
        t0 = time.time()
        model, tok = load(repo)
        print(f"  loaded in {time.time() - t0:.1f}s")

        # 1. main workload: 512-token prompt, N generated tokens
        prompt = filler(512)
        warm = profile_generation(model, tok, prompt, 8)          # warm-up
        res = profile_generation(model, tok, prompt, args.gen_tokens)
        # prefill vs decode split, derived from measured throughputs
        prefill_ms = round(res["prompt_tokens"] / res["prompt_tps"] * 1000, 1) \
            if res["prompt_tps"] else None
        decode_ms = round(res["gen_tokens"] / res["generation_tps"] * 1000, 1) \
            if res["generation_tps"] else None
        precision[prec] = {**res, "prefill_ms": prefill_ms, "decode_ms": decode_ms}
        print(f"  ttft={res['ttft_ms']}ms itl={res['itl_ms']}ms "
              f"gen_tps={res['generation_tps']} mem={res['peak_memory_gb']}GB")

        # 2. TTFT + memory vs prompt length
        ttfts, mems = [], []
        for L in ctx_lengths:
            r = profile_generation(model, tok, filler(L), 4)
            ttfts.append(r["ttft_ms"])
            mems.append(r["peak_memory_gb"])
        ctx_sweep["ttft_ms"][prec] = ttfts
        ctx_sweep["peak_memory_gb"][prec] = mems
        print(f"  ttft vs ctx {ctx_lengths}: {ttfts}")

        # 2b. does quantization actually cost accuracy? measure it.
        q = measure_quality(model, tok)
        quality[prec] = q
        print(f"  quality: {q}")

        # 3. KV cache on vs off (measured once, on 4bit, to bound runtime)
        if prec == "4bit":
            base = filler(256)
            base_ids = tok.encode(base)
            with_cache = profile_generation(model, tok, base, kv_steps)
            # cacheless: re-run a real forward pass over the growing sequence
            cumulative, running = [], 0.0
            for step in range(kv_steps):
                grown = tok.decode(base_ids + [base_ids[-1]] * step)
                running += time_forward(model, tok, grown)
                cumulative.append(round(running / 1000, 3))
            # cached cumulative: prefill once then per-token
            per_tok = (with_cache["itl_ms"] or 0) / 1000
            pf = (with_cache["ttft_ms"] or 0) / 1000
            cached_cum = [round(pf + per_tok * i, 3) for i in range(kv_steps)]
            kv = {"tokens": list(range(kv_steps)),
                  "with_cache_s": cached_cum,
                  "without_cache_s": cumulative,
                  "speedup_x": round(cumulative[-1] / max(1e-9, cached_cum[-1]), 1)}
            print(f"  KV cache speedup at {kv_steps} tokens: {kv['speedup_x']}x")

        del model, tok
        gc.collect()
        mx.clear_cache()

    p = precision
    headline = {
        "mem_saving_4bit_pct": round(
            (1 - p["4bit"]["peak_memory_gb"] / p["bf16"]["peak_memory_gb"]) * 100, 1),
        "tps_gain_4bit_pct": round(
            (p["4bit"]["generation_tps"] / p["bf16"]["generation_tps"] - 1) * 100, 1),
        "ttft_best": min(p, key=lambda k: p[k]["ttft_ms"]),
        "kv_speedup_x": kv["speedup_x"] if kv else None,
        "arith_drop_4bit_pts": round(
            quality["bf16"]["arithmetic"] - quality["4bit"]["arithmetic"], 1),
        "recall_drop_4bit_pts": round(
            quality["bf16"]["recall"] - quality["4bit"]["recall"], 1),
    }

    data = {
        "data_source": "real local GPU measurements",
        "hardware": "Apple M4, 16 GB unified memory (MLX / Metal)",
        "model": BASE_MODEL,
        "generated_at": time.strftime("%Y-%m-%d %H:%M"),
        "gen_tokens": args.gen_tokens,
        "precisions": list(MODELS),
        "precision": precision,
        "quality": quality,
        "ctx_sweep": ctx_sweep,
        "kv": kv,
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
