"""NOTE: SIMULATED runner. Writes results/simulated.json and
dashboard/data_simulated.js so it cannot overwrite the real local-GPU
measurements produced by run_real.py.
"""
"""Sweep precision, batch size, context length, and KV cache on/off.

Writes results/results.json and dashboard/data.js.
"""

import json
import os

from profiler import GenConfig, SimulatedBackend, QUALITY

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    be = SimulatedBackend(seed=7)

    # 1. Precision sweep at a fixed workload
    precisions = ["fp16", "int8", "int4"]
    prec = {}
    for p in precisions:
        r = be.measure(GenConfig(precision=p, batch_size=1, context_len=2048, gen_tokens=256))
        prec[p] = {
            "ttft_ms": round(r.ttft_ms, 1),
            "itl_ms": round(r.itl_ms, 2),
            "tokens_per_s": round(r.tokens_per_s, 1),
            "memory_gb": round(r.memory_gb, 2),
            "prefill_ms": round(r.prefill_ms, 1),
            "decode_ms": round(r.decode_ms, 1),
        }

    # 2. Batch-size sweep (fp16 and int4)
    batches = [1, 2, 4, 8, 16, 32]
    batch_sweep = {"batches": batches, "throughput": {}, "itl": {}}
    for p in ["fp16", "int4"]:
        tps, itl = [], []
        for b in batches:
            r = be.measure(GenConfig(precision=p, batch_size=b, context_len=1024, gen_tokens=128))
            tps.append(round(r.tokens_per_s, 1))
            itl.append(round(r.itl_ms, 2))
        batch_sweep["throughput"][p] = tps
        batch_sweep["itl"][p] = itl

    # 3. Context-length sweep
    ctxs = [512, 1024, 2048, 4096, 8192, 16384, 32768]
    ctx_sweep = {"context": ctxs, "ttft_ms": {}, "memory_gb": {}}
    for p in precisions:
        ttft, mem = [], []
        for c in ctxs:
            r = be.measure(GenConfig(precision=p, batch_size=1, context_len=c, gen_tokens=64))
            ttft.append(round(r.ttft_ms, 1))
            mem.append(round(r.memory_gb, 2))
        ctx_sweep["ttft_ms"][p] = ttft
        ctx_sweep["memory_gb"][p] = mem

    # 4. KV cache on vs off: cumulative generation time
    kv = {"tokens": list(range(0, 129, 8)), "with_cache_s": [], "without_cache_s": []}
    r_on = be.measure(GenConfig(precision="fp16", context_len=1024, gen_tokens=128, kv_cache=True))
    r_off = be.measure(GenConfig(precision="fp16", context_len=1024, gen_tokens=128, kv_cache=False))
    for n in kv["tokens"]:
        kv["with_cache_s"].append(round((r_on.prefill_ms + sum(r_on.itl_trace[:n])) / 1000, 3))
        kv["without_cache_s"].append(round((r_off.prefill_ms + sum(r_off.itl_trace[:n])) / 1000, 3))

    # 5. Headline deltas vs fp16
    def delta(a, b):
        return round((a - b) / b * 100, 1)

    headline = {
        "int4_mem_saving_pct": -delta(prec["int4"]["memory_gb"], prec["fp16"]["memory_gb"]),
        "int4_tps_gain_pct": delta(prec["int4"]["tokens_per_s"], prec["fp16"]["tokens_per_s"]),
        "int4_math_drop_pts": round((QUALITY["fp16"]["math"] - QUALITY["int4"]["math"]) * 100, 1),
        "kv_speedup_x": round(kv["without_cache_s"][-1] / kv["with_cache_s"][-1], 1),
    }

    data = {
        "precision": prec,
        "batch_sweep": batch_sweep,
        "ctx_sweep": ctx_sweep,
        "kv": kv,
        "quality": QUALITY,
        "headline": headline,
    }

    with open(os.path.join(HERE, "results", "simulated.json"), "w") as f:
        json.dump(data, f, indent=2)
    with open(os.path.join(HERE, "dashboard", "data_simulated.js"), "w") as f:
        f.write("window.DATA = " + json.dumps(data) + ";\n")

    print(f"precision sweep: {prec}")
    print(f"headline: {headline}")
    print("wrote results/results.json and dashboard/data.js")


if __name__ == "__main__":
    main()
