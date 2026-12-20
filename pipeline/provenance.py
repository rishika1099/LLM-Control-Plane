"""Provenance: prove every number in data/ against the repo it came from.

The measured values the gates rely on were copied by hand from 26 repos.
Those repos now live in sources/, so the copy can be checked instead of
trusted. Each CHECK names a value in data/, the file in sources/ it came
from, and how to derive it. A drift in either side fails CI.

`tol` is the rounding allowed, in the unit of the value. `note` explains
any tolerance wider than plain rounding.
"""
import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources"


@lru_cache(maxsize=None)
def _load(path: str):
    return json.loads((ROOT / path).read_text())


def index() -> list[dict]:
    """The 26 merged repos: stage, commit, finding, and who uses them."""
    return _load("data/sources.json")["repos"]


def _results(repo: str) -> dict:
    entry = next(r for r in index() if r["repo"] == repo)
    return _load(f"sources/{repo}/{entry['results']}")


def _check(name, repo, copied, derived, tol=0.0, note=""):
    if isinstance(copied, (int, float)) and isinstance(derived, (int, float)):
        ok = abs(copied - derived) <= tol + 1e-9
    else:
        ok = copied == derived
    return {"name": name, "repo": repo, "copied": copied, "source": derived,
            "tol": tol, "note": note, "ok": ok}


def verify() -> list[dict]:
    opt = _load("data/optimise_results.json")
    conf = _load("data/confidence_results.json")
    bench = _load("data/benchmark_results.json")
    router = _load("data/router_results.json")
    out = []

    def add(*args, **kw):
        out.append(_check(*args, **kw))

    repo = "Real-Cross-Model-Benchmark"
    src = _results(repo)
    for model, r in bench["results"].items():
        add(f"benchmark {model}", repo, r, src["results"][model])

    repo = "LLM-Model-Router-Benchmark"
    src = _results(repo)
    for model, price in router["prices_usd_per_mtok"].items():
        add(f"price {model}", repo, price, src["prices_usd_per_mtok"][model])
    for policy, summary in router["summary"].items():
        for key, value in summary.items():
            add(f"router {policy} {key}", repo, value,
                src["summary"][policy][key])

    repo = "LLM-Self-Consistency-Calibration"
    src = _results(repo)["results"]
    for model, c in conf["calibration"].items():
        add(f"ece {model}", repo, c["ece_pct"], src[model]["ece_pct"])
        add(f"buckets {model}", repo, c["buckets"], {
            str(int(b["agreement_pct"])): {"accuracy_pct": b["accuracy_pct"],
                                           "n": b["n"]}
            for b in src[model]["buckets"].values()})

    repo = "Agent-Cost-Vs-Accuracy-Frontier"
    src = _results(repo)["architectures"]
    for arch, a in conf["architectures"].items():
        add(f"{arch} accuracy", repo, a["accuracy_pct"],
            100 * src[arch]["accuracy"])
        add(f"{arch} tokens", repo, a["avg_tokens"], src[arch]["avg_tokens"])

    repo = "LLM-Long-Context-Stress-Tests"
    src = _results(repo)
    cells = [v for m in src["results"].values()
             for row in m["grid"].values() for v in row]
    lc = conf["long_context"]
    add("needle accuracy, every cell", repo,
        lc["needle_accuracy_pct_all_models_all_depths"], min(cells))
    add("longest context measured", repo, lc["max_measured_tokens"],
        max(src["lengths"]))

    repo = "Underspecified-Question-Detector"
    src, amb = _results(repo), conf["ambiguity"]
    add("ambiguity AUC", repo, amb["auc"], src["detection"]["auc"])
    add("entropy cutoff", repo, amb["entropy_threshold"],
        src["detection"]["threshold"])
    add("cutoff accuracy", repo, amb["accuracy_pct"],
        100 * src["detection"]["accuracy"], tol=0.05)
    add("questions", repo, [amb["questions"], amb["ambiguous_questions"]],
        [src["n_questions"], src["n_ambiguous"]])

    repo = "Tokenizer-Cost-Across-Languages"
    src, tok = _results(repo), _load("data/tokenizer_results.json")
    enc = src["latest"]
    add("encoding", repo, tok["encoding"], enc)
    for script, v in tok["scripts"].items():
        rates = sorted(lang["chars_per_token"][enc]
                       for lang in src["languages"].values()
                       if lang["script"] == script)
        mid = len(rates) // 2
        median = rates[mid] if len(rates) % 2 else \
            (rates[mid - 1] + rates[mid]) / 2
        add(f"{script} characters per token", repo,
            [v["chars_per_token"], v["languages"]],
            [round(median, 3), len(rates)])

    repo = "Speculative-Decoding-Bench"
    src, o = _results(repo), opt["speculative_decoding"]
    add("acceptance alpha", repo, o["acceptance_alpha"],
        src["headline"]["mean_acceptance_pct"] / 100)
    add("draft cost ratio c", repo, o["draft_cost_ratio_c"],
        src["theory"]["draft_cost_ratio_c"])
    speedups = [t["speedup_x"] for t in src["per_task"].values()]
    add("best speedup", repo, o["best_speedup"], max(speedups))
    add("worst speedup", repo, o["worst_speedup"], min(speedups))
    add("tasks won", repo, o["tasks_won"], sum(s > 1 for s in speedups))

    repo = "Chain-Of-Thought-Early-Exit"
    src, o = _results(repo)["headline"], opt["early_exit"]
    add("tokens saved", repo, o["tokens_saved_pct"], src["token_saving_pct"])
    add("accuracy lost", repo, o["accuracy_lost_points"],
        -src["accuracy_delta_pts"])

    repo = "Mixed-Precision-Layer-Search"
    src, o = _results(repo), opt["mixed_precision"]
    add("size reduction", repo, o["size_reduction_pct_at_full_accuracy"],
        src["size_saving_at_matched_acc_pct"])
    add("bit assignment", repo, o["assignment_bits"],
        src["smallest_mixed"]["assignment"])
    add("average bits by layer", repo, list(o["avg_bits_by_layer"].values()),
        [src["avg_bits_per_layer"][i] for i in (1, 2, 0)],
        note="data/ lists layers alphabetically")

    repo = "Distilled-Model-Audit"
    src, o = _results(repo), opt["distillation"]
    head = src["headline"]
    add("compression", repo, o["compression_x"], head["compression"])
    add("headline accuracy loss", repo, o["headline_accuracy_loss_points"],
        100 * head["accuracy_gap_to_teacher"], tol=0.05)
    add("worst-class loss", repo, o["worst_class_loss_points"],
        100 * head["worst_class_gap"], tol=0.05)
    add("distilled vs scratch", repo, o["distilled_vs_scratch_points"],
        100 * src["distillation_accuracy_gain_mean"])
    add("student calibration error", repo, o["calibration_error_student"],
        head["arms"]["distilled"]["ece"])
    add("teacher calibration error", repo, o["calibration_error_teacher"],
        src["teacher"]["ece"], tol=0.0001)

    repo = "Shape-Bucketing-For-Recompilation"
    src, o = _results(repo), opt["shape_bucketing"]
    add("optimal boundaries", repo, o["optimal_boundaries"],
        src["best"]["boundaries"])
    add("optimal total", repo, o["optimal_total_s"],
        src["best"]["total_ms"] / 1000, tol=0.05)
    add("saving vs best naive", repo, o["saving_vs_best_naive_pct"],
        src["saving_vs_naive_pct"])

    repo = "Attention-Kernel-Roofline-Benchmark"
    src, o = _results(repo), opt["roofline"]
    ms = {r["kernel"]: 1000 * r["seconds"] for r in src["rows"]
          if r["seq_len"] == 8192}
    at = o["at_8192_ms"]
    add("SDPA ms at 8192", repo, at["framework_sdpa"],
        round(ms["framework SDPA"], 1), tol=5)
    add("naive ms at 8192", repo, at["naive"], round(ms["naive"], 1), tol=10,
        note="README quotes rounded timings across runs")
    add("chunked ms at 8192", repo, at["chunked_python_loop"],
        round(ms["chunked (flash-style)"], 1), tol=5)
    add("roofline ridge", repo, o["ridge_flop_per_byte"], src["ridge_point"],
        tol=0.7, note="README reports 28.6 to 28.8 across idle runs; the "
                      "saved run measured 29.35")
    add("naive scratch", repo, o["naive_scratch_gb_at_8192"],
        src["headline"]["naive_scratch_gb_at_longest"], tol=0.006)

    local = _load("data/local_variants.json")
    repo = "Local-LLM-Energy-Cost-Frontier"
    src = _results(repo)
    add("energy measured", repo, local["energy"]["measured"],
        src["energy_available"])
    for row in src["rows"]:
        v = local["variants"][row["config"]]
        add(f"{row['config']} sweep", repo,
            [v["repo"], v["speculative_draft"], v["sweep"]],
            [row["repo"], row["speculative"],
             {"accuracy_pct": round(100 * row["accuracy"], 1),
              "problems": row["n_problems"],
              "tokens_per_second": row["tokens_per_second"],
              "peak_memory_gb": row["peak_memory_gb"]}])

    repo = "LLM-Inference-Profiler"
    src = _results(repo)
    add("hardware", repo, local["profiler_hardware"], src["hardware"])
    sweep = src["ctx_sweep"]
    for prec in src["precisions"]:
        p, m = local["variants"][f"1.5B-{prec}"]["profile"], \
            src["precision"][prec]
        add(f"{prec} latency and memory", repo,
            [p[k] for k in ("ttft_ms", "itl_ms", "generation_tps",
                            "prompt_tokens", "peak_memory_gb")],
            [m[k] for k in ("ttft_ms", "itl_ms", "generation_tps",
                            "prompt_tokens", "peak_memory_gb")])
        add(f"{prec} quality", repo, [p["arithmetic_pct"], p["recall_pct"]],
            [src["quality"][prec]["arithmetic"],
             src["quality"][prec]["recall"]])
        add(f"{prec} by prompt length", repo,
            [p["ttft_ms_by_context"], p["peak_memory_gb_by_context"]],
            [dict(zip(map(str, sweep["context"]), sweep["ttft_ms"][prec])),
             dict(zip(map(str, sweep["context"]),
                      sweep["peak_memory_gb"][prec]))])

    repo = "GPU-Memory-Fragmentation-Diagnosis"
    src, o = _results(repo), opt["fragmentation"]
    add("cliff sigma", repo, o["cliff_sigma_mb"], src["threshold_spread_mb"])
    add("reserved below cliff", repo, o["reserved_mb_below"],
        src["baseline_reserved_mb"], tol=0.5)
    add("reserved above cliff", repo, o["reserved_mb_above"],
        src["peak_reserved_mb"], tol=0.5)
    add("capacity difference", repo, o["capacity_difference_pct"],
        src["capacity_gap_pct"], tol=0.05)
    return out


if __name__ == "__main__":
    import sys
    checks = verify()
    for c in checks:
        mark = "ok  " if c["ok"] else "DRIFT"
        print(f"{mark} {c['repo']}: {c['name']}"
              + (f"  ({c['note']})" if c["note"] else "")
              + ("" if c["ok"] else f"  {c['copied']} vs {c['source']}"))
    bad = [c for c in checks if not c["ok"]]
    print(f"\n{len(checks) - len(bad)}/{len(checks)} copied values match "
          "their source repo")
    sys.exit(1 if bad else 0)
