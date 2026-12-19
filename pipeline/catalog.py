"""Stage 1 — benchmark results -> measured model catalog.

Merges Real-Cross-Model-Benchmark results (quality / structured validity /
latency per model) with LLM-Model-Router-Benchmark prices. Fields that were
never measured stay None: the router must reason about unknowns explicitly
instead of routing on invented numbers.
"""
import json
from dataclasses import dataclass, field, asdict
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


@dataclass
class ModelEntry:
    id: str                      # "provider:model"
    provider: str
    model: str
    reasoning_accuracy_pct: float | None = None
    structured_valid_pct: float | None = None
    ttft_ms: float | None = None
    total_latency_ms: float | None = None
    tokens_per_s: float | None = None
    price_in_per_mtok: float | None = None
    price_out_per_mtok: float | None = None
    # quality measured on a *different* eval than the benchmark's reasoning set
    alt_quality_pct: float | None = None
    alt_quality_note: str | None = None
    provenance: dict = field(default_factory=dict)

    def est_cost_usd(self, tokens_in: int, tokens_out: int) -> float | None:
        if self.price_in_per_mtok is None or self.price_out_per_mtok is None:
            return None
        return (tokens_in * self.price_in_per_mtok
                + tokens_out * self.price_out_per_mtok) / 1e6


def build_catalog(data_dir: Path = DATA) -> list[ModelEntry]:
    bench = json.loads((data_dir / "benchmark_results.json").read_text())
    router = json.loads((data_dir / "router_results.json").read_text())
    prices = router["prices_usd_per_mtok"]

    entries: dict[str, ModelEntry] = {}
    for mid, r in bench["results"].items():
        provider, model = mid.split(":", 1)
        e = ModelEntry(id=mid, provider=provider, model=model)
        e.reasoning_accuracy_pct = r["reasoning"]["accuracy_pct"]
        e.structured_valid_pct = r["structured"]["valid_pct"]
        e.ttft_ms = r["latency"]["ttft_ms"]
        e.total_latency_ms = r["latency"]["total_ms"]
        e.tokens_per_s = r["latency"]["tokens_per_s"]
        e.provenance["quality_latency"] = (
            f"Real-Cross-Model-Benchmark {bench['generated_at']} "
            f"(reasoning n={bench['counts']['reasoning']}, "
            f"structured n={bench['counts']['structured']})")
        if model in prices:
            e.price_in_per_mtok, e.price_out_per_mtok = prices[model]
            e.provenance["price"] = f"LLM-Model-Router-Benchmark {router['generated_at']}"
        entries[mid] = e

    # The cheap model from the router run was never in the cross-model
    # benchmark, so its quality number comes from a different (mixed-task)
    # eval. Keep it, but label it non-comparable rather than blending.
    cheap = router["cheap_model"]
    s = router["summary"]["always-cheap"]
    e = ModelEntry(id=f"openai:{cheap}", provider="openai", model=cheap)
    e.alt_quality_pct = s["accuracy_pct"]
    e.alt_quality_note = (f"mixed-task accuracy over {router['n_requests']} requests "
                          f"{router['task_mix']} — NOT comparable to reasoning_accuracy_pct")
    e.total_latency_ms = float(s["mean_latency_ms"])
    e.price_in_per_mtok, e.price_out_per_mtok = prices[cheap]
    e.provenance["quality_latency"] = f"LLM-Model-Router-Benchmark {router['generated_at']}"
    e.provenance["price"] = f"LLM-Model-Router-Benchmark {router['generated_at']}"
    entries[e.id] = e

    return sorted(entries.values(), key=lambda x: x.id)


def catalog_json(entries: list[ModelEntry]) -> str:
    return json.dumps([asdict(e) for e in entries], indent=2)


if __name__ == "__main__":
    print(catalog_json(build_catalog()))
