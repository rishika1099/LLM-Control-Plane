"""Stage 2 — optimise inference: a decision gate, not a conveyor belt.

These repos are alternative optimisations and diagnostics, several with
negative measured results. That is the point: profile the workload,
enable only what pays, and say "measure first" where nothing was
measured. Every gate returns a decision record with the evidence it
rests on, so "we don't enable speculative decoding here" is a finding,
not an omission.

Decisions: enable | disable | measure_first | external (team repo,
linked not absorbed).
"""
import json
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
RESULTS = json.loads((DATA / "optimise_results.json").read_text())


def _decision(gate, decision, reason, evidence, predicted=None):
    return {"gate": gate, "decision": decision, "reason": reason,
            "evidence": evidence, "predicted": predicted}


# ------------------------------------------------------- speculative decoding
def speculative_speedup(alpha: float, c: float, gamma: int) -> float:
    """Closed form from the bench repo: E[tokens] / (gamma*c + 1)."""
    if alpha >= 1:
        expected = gamma + 1
    else:
        expected = (1 - alpha ** (gamma + 1)) / (1 - alpha)
    return expected / (gamma * c + 1)


def gate_speculative_decoding(alpha=None, c=None, hosted_api=False) -> dict:
    m = RESULTS["speculative_decoding"]
    if hosted_api:
        return _decision("speculative_decoding", "disable",
                         "hosted API: decoding internals are the provider's, "
                         "there is no draft model to run", m)
    alpha = m["acceptance_alpha"] if alpha is None else alpha
    c = m["draft_cost_ratio_c"] if c is None else c
    sweep = {g: round(speculative_speedup(alpha, c, g), 3) for g in range(1, 9)}
    best_gamma = max(sweep, key=sweep.get)
    # Bar is 1.15, not 1.0: the closed form ignores verify/sampling
    # overhead, and in the measured regime it predicts 1.075x at gamma=1
    # while the real run lost on 3 of 4 tasks (best 1.21x, code only).
    if sweep[best_gamma] > 1.15:
        return _decision("speculative_decoding", "enable",
                         f"predicted {sweep[best_gamma]}x at gamma={best_gamma} "
                         f"(alpha={alpha}, c={c}) clears the 1.15 bar",
                         m, {"speedup_by_gamma": sweep, "best_gamma": best_gamma})
    return _decision("speculative_decoding", "disable",
                     f"best predicted speedup {sweep[best_gamma]}x at "
                     f"gamma={best_gamma} (alpha={alpha}, c={c}) does not clear "
                     "the 1.15 bar (closed form ignores overhead); acceptance "
                     "is fine, the draft is not cheap enough. Measured: lost "
                     "on 3 of 4 tasks in this regime",
                     m, {"speedup_by_gamma": sweep, "best_gamma": best_gamma})


# ---------------------------------------------------------------- early exit
def gate_early_exit(model_params_b=None, hosted_api=False) -> dict:
    m = RESULTS["early_exit"]
    if hosted_api:
        return _decision("early_exit", "disable",
                         "hosted API: no mid-stream halt control", m)
    if model_params_b is not None and model_params_b <= 2:
        return _decision("early_exit", "disable",
                         "measured at 1.5B: saved 0.0% of tokens, lost 16.6 "
                         "accuracy points, fired on 0% at k=3. Answer-stability "
                         "is not a safe exit signal at this scale", m)
    return _decision("early_exit", "measure_first",
                     "only measured at 1.5B, where it failed; larger models "
                     "are unmeasured, so run the bench before enabling", m)


# ------------------------------------------------------------ mixed precision
def gate_mixed_precision(hosted_api=False) -> dict:
    m = RESULTS["mixed_precision"]
    if hosted_api:
        return _decision("mixed_precision", "disable",
                         "hosted API: weights are the provider's", m)
    return _decision("mixed_precision", "enable",
                     "per-layer search beat uniform quantisation: 17.1% "
                     "smaller at full accuracy, assignment [3,4,3] bits. "
                     "Largest layer is most compressible (~2.3 bits), output "
                     "layer holds precision (~3.8). Caveat: measured on an "
                     "MLP; the transferable part is the search, re-run it "
                     "per model", m)


# --------------------------------------------------------------- distillation
def gate_distillation(size_reduction_needed=False, saturated_task=True) -> dict:
    m = RESULTS["distillation"]
    if not size_reduction_needed:
        return _decision("distillation", "disable",
                         "no size constraint declared; compression without a "
                         "reason is just accuracy loss", m)
    return _decision("distillation", "measure_first",
                     "compression is real (16.9x) but on the measured "
                     "saturated task distillation bought -0.03 points over "
                     "training the small model from scratch, while worst-class "
                     "loss was 2.0x the headline and calibration 1.5x worse. "
                     "Train the small model both ways and issue the audit "
                     "receipt (worst class, agreement, calibration) before "
                     "choosing", m)


# ------------------------------------------------------------- shape bucketing
def optimal_buckets(lengths, k, compile_ms=800, per_token_ms=0.02):
    """Exact DP bucketing (1-D, ceiling cost) from the storms repo.

    Minimises compile_ms * buckets + padding_tokens * per_token_ms.
    Returns (boundaries, total_ms, padding_tokens).
    """
    counts = Counter(lengths)
    xs = sorted(counts)
    n = len(xs)
    # prefix sums so pad[i][j] is O(1): ceiling * count - sum of lengths
    pref_c, pref_s = [0], [0]
    for x in xs:
        pref_c.append(pref_c[-1] + counts[x])
        pref_s.append(pref_s[-1] + counts[x] * x)
    pad = [[xs[j] * (pref_c[j + 1] - pref_c[i]) - (pref_s[j + 1] - pref_s[i])
            for j in range(n)] for i in range(n)]
    INF = float("inf")
    dp = [[INF] * (k + 1) for _ in range(n)]
    choice = [[None] * (k + 1) for _ in range(n)]
    for i in range(n):
        dp[i][1] = compile_ms + pad[i][n - 1] * per_token_ms
        choice[i][1] = n - 1
    for b in range(2, k + 1):
        for i in range(n - b + 1):
            for j in range(i, n - b + 1):
                cost = compile_ms + pad[i][j] * per_token_ms + dp[j + 1][b - 1]
                if cost < dp[i][b]:
                    dp[i][b] = cost
                    choice[i][b] = j
    boundaries, i, b = [], 0, k
    while b >= 1 and i < n:
        j = choice[i][b]
        boundaries.append(xs[j])
        i, b = j + 1, b - 1
    padding = 0
    lo = 0
    for boundary in boundaries:
        padding += sum(c * (boundary - x) for x, c in counts.items()
                       if lo < x <= boundary)
        lo = boundary
    return boundaries, round(dp[0][k], 1), padding


def gate_shape_bucketing(lengths=None, compiled_engine=True) -> dict:
    m = RESULTS["shape_bucketing"]
    if not compiled_engine:
        return _decision("shape_bucketing", "disable",
                         "no compiled engine, so no per-shape specialisation "
                         "to storm", m)
    if not lengths:
        return _decision("shape_bucketing", "measure_first",
                         "measured stream had 282 distinct lengths over 4,000 "
                         "requests; DP-optimal 3 buckets beat both naive "
                         "extremes by 44.8%. Supply your length distribution "
                         "to place boundaries where your mass is", m)
    best = None
    for k in range(1, 9):
        boundaries, total_ms, padding = optimal_buckets(lengths, k)
        if best is None or total_ms < best[1]:
            best = (boundaries, total_ms, padding, k)
    distinct = len(set(lengths))
    naive_ms = distinct * m["compile_ms"]
    boundaries, total_ms, padding, k = best
    return _decision("shape_bucketing", "enable",
                     f"{distinct} distinct lengths would be {distinct} compiles "
                     f"({naive_ms/1000:.1f}s); DP-optimal {k} buckets at "
                     f"{boundaries} totals {total_ms/1000:.2f}s",
                     m, {"boundaries": boundaries, "buckets": k,
                         "total_ms": total_ms, "padding_tokens": padding,
                         "naive_compile_ms": naive_ms})


# ------------------------------------------------------------------- kernels
def gate_attention_kernel(seq_len=8192, memory_gb=16, hosted_api=False) -> dict:
    m = RESULTS["roofline"]
    if hosted_api:
        return _decision("attention_kernel", "disable",
                         "hosted API: kernel choice is the provider's", m)
    scratch_gb = m["naive_scratch_gb_at_8192"] * (seq_len / 8192) ** 2
    return _decision("attention_kernel", "enable",
                     f"use the framework fused SDPA kernel. Naive attention's "
                     f"intensity asymptotes at 15.9 FLOP/byte, below this "
                     f"machine's ~28.7 ridge, and needs ~{scratch_gb:.2f} GB "
                     f"scratch at seq {seq_len}; the hand-written streaming "
                     "loop is compute-bound but slower than naive (dispatch "
                     "overhead). At 8192 measured: SDPA 150ms, naive 390ms, "
                     "chunked loop 660ms", m,
                     {"naive_scratch_gb": round(scratch_gb, 2),
                      "fits_memory": scratch_gb < memory_gb})


# -------------------------------------------------------------- fragmentation
def gate_fragmentation(sigma_mb=None, goal="footprint") -> dict:
    m = RESULTS["fragmentation"]
    if goal == "capacity":
        return _decision("fragmentation_bucketing", "disable",
                         "measured: size diversity is a footprint problem, "
                         "not capacity. Under a hard cap both arms held "
                         "nearly the same useful data (2.1% apart), so if "
                         "you are debugging OOM, bucketing is not the fix", m)
    if sigma_mb is None:
        return _decision("fragmentation_bucketing", "measure_first",
                         "past sigma~14MB the allocator reserved 2x "
                         "(1024->2048MB) for the same 128MB live payload; "
                         "measure your allocation-size spread first", m)
    if sigma_mb > m["cliff_sigma_mb"]:
        return _decision("fragmentation_bucketing", "enable",
                         f"sigma {sigma_mb}MB is past the ~14MB cliff; rounding "
                         "allocations to 32MB multiples bought the gigabyte "
                         "back (2048->1024MB reserved) while wasting 25% per "
                         "allocation", m)
    return _decision("fragmentation_bucketing", "disable",
                     f"sigma {sigma_mb}MB is below the ~14MB cliff; allocator "
                     "behaviour was bit-identical across seeds there", m)


# ------------------------------------------------------------- local variant
LOCAL = json.loads((DATA / "local_variants.json").read_text())


def _footprint_gb(v: dict) -> float:
    """Largest peak memory either repo measured for this variant."""
    peaks = [v["sweep"]["peak_memory_gb"]]
    if v["profile"]:
        peaks += v["profile"]["peak_memory_gb_by_context"].values()
    return max(peaks)


def _ttft_ms(v: dict, prompt_tokens: int) -> float | None:
    """Measured TTFT at the shortest measured prompt length that covers
    prompt_tokens. None when this variant or this length was never measured."""
    if not v["profile"]:
        return None
    by_ctx = v["profile"]["ttft_ms_by_context"]
    covering = [int(c) for c in by_ctx if int(c) >= prompt_tokens]
    return by_ctx[str(min(covering))] if covering else None


def gate_local_variant(memory_gb=None, max_ttft_ms=None, prompt_tokens=None,
                       hosted_api=False) -> dict:
    """Which local Qwen2.5 build to run, given the memory the model may use
    and an optional time-to-first-token limit. Every number is measured on
    the Mac; energy was not, so it is never a factor."""
    evidence = {"variants": LOCAL["variants"], "energy": LOCAL["energy"]}
    if hosted_api:
        return _decision("local_variant", "disable",
                         "hosted API: no local build to choose", evidence)
    if memory_gb is None:
        return _decision("local_variant", "measure_first",
                         "say how much memory the model may use. Measured "
                         "peaks: " + ", ".join(
                             f"{k} {_footprint_gb(v):.2f} GB"
                             for k, v in LOCAL["variants"].items()), evidence)
    # Speculative decoding has its own gate; the sweep's run is evidence there.
    plain = {k: v for k, v in LOCAL["variants"].items()
             if not v["speculative_draft"]}
    rejected, fits = {}, {}
    for k, v in plain.items():
        need = _footprint_gb(v)
        if need > memory_gb:
            rejected[k] = f"needs {need:.2f} GB"
            continue
        if max_ttft_ms is not None:
            t = _ttft_ms(v, prompt_tokens or 0)
            if t is None:
                rejected[k] = "time to first token not measured" + (
                    f" at {prompt_tokens} tokens" if v["profile"] else "")
                continue
            if t > max_ttft_ms:
                rejected[k] = f"first token after {t:.0f} ms"
                continue
        fits[k] = v
    predicted = {"rejected": rejected, "energy_per_token": None}
    if not fits:
        limit = f"{memory_gb} GB" + (f" and {max_ttft_ms} ms to first token"
                                     if max_ttft_ms is not None else "")
        return _decision("local_variant", "disable",
                         f"no local build was measured to fit {limit}; route to a "
                         "hosted model", evidence, predicted)
    # Most accurate on the sweep, then fastest decode.
    best = max(fits, key=lambda k: (fits[k]["sweep"]["accuracy_pct"],
                                    fits[k]["sweep"]["tokens_per_second"]))
    v = fits[best]
    reason = (f"{best}: {v['sweep']['accuracy_pct']:.0f}% on "
              f"{v['sweep']['problems']} problems, "
              f"{v['sweep']['tokens_per_second']:.0f} tokens/s, peak "
              f"{_footprint_gb(v):.2f} GB")
    if best == "1.5B-4bit":
        reason += (". Caveat: on the profiler's 16 harder arithmetic "
                   "questions 4-bit got one fewer right than 8-bit and bf16")
    if v["params_b"] < 1.5:
        reason += (". The 1.5B builds do not fit; 0.5B got 2 of 12 problems "
                   "wrong that every 1.5B build got right, and its memory was "
                   "measured on short prompts only")
    if max_ttft_ms is not None:
        reason += (f". First token in {_ttft_ms(v, prompt_tokens or 0):.0f} ms"
                   " (one measured run)")
    reason += ". Energy not measured"
    predicted["variant"] = best
    predicted["repo"] = v["repo"]
    return _decision("local_variant", "enable", reason, evidence, predicted)


# ------------------------------------------------------------------ KV cache
def gate_kv_cache() -> dict:
    return _decision("kv_cache_optimisation", "external",
                     "KV-Cache-Optimization is a team repo: link it as a case "
                     "study, do not absorb it into this pipeline", {})


def evaluate_workload(profile: dict) -> dict:
    """Run every gate against a workload profile; return decision records."""
    hosted = profile.get("hosted_api", False)
    decisions = [
        gate_speculative_decoding(profile.get("spec_alpha"),
                                  profile.get("spec_c"), hosted),
        gate_early_exit(profile.get("model_params_b"), hosted),
        gate_mixed_precision(hosted),
        gate_distillation(profile.get("size_reduction_needed", False)),
        gate_shape_bucketing(profile.get("request_lengths"),
                             profile.get("compiled_engine", not hosted)),
        gate_attention_kernel(profile.get("seq_len", 8192),
                              profile.get("memory_gb", 16), hosted),
        gate_fragmentation(profile.get("alloc_sigma_mb"),
                           profile.get("memory_goal", "footprint")),
        gate_local_variant(profile.get("memory_gb", 16),
                           profile.get("max_ttft_ms"),
                           profile.get("prompt_tokens"), hosted),
        gate_kv_cache(),
    ]
    summary = Counter(d["decision"] for d in decisions)
    return {"profile": {k: v for k, v in profile.items()
                        if k != "request_lengths"},
            "decisions": decisions, "summary": dict(summary)}


if __name__ == "__main__":
    import random
    rng = random.Random(7)
    lengths = [max(12, int(rng.gauss(140, 70))) for _ in range(4000)]
    report = evaluate_workload({
        "hosted_api": False, "model_params_b": 1.5,
        "size_reduction_needed": True, "request_lengths": lengths,
        "seq_len": 8192, "alloc_sigma_mb": 20})
    for d in report["decisions"]:
        print(f"{d['decision']:>13}  {d['gate']}: {d['reason']}")
    print("\nsummary:", report["summary"])
