"""Stage 3a — routing policy over the measured catalog.

Unlike the original router.py, there is no hand-written catalog: every
number comes from Stage 1 measurements, and a model with an unmeasured
field cannot silently satisfy a constraint on that field.
"""
from dataclasses import dataclass, field

from .catalog import ModelEntry


@dataclass
class RouteRequest:
    task: str = "chat"                 # classification|extraction|chat|reasoning|code
    prompt_tokens: int = 200
    expected_output_tokens: int = 150
    min_reasoning_accuracy_pct: float | None = None
    structured_required: bool = False
    latency_budget_ms: float | None = None
    allow_unknown_price: bool = False
    allow_unknown_latency: bool = False


@dataclass
class RouteDecision:
    chosen: ModelEntry | None
    ranked: list[ModelEntry]           # eligible, best first (fallback order)
    rejected: dict[str, list[str]]     # model id -> reasons
    explanation: list[str] = field(default_factory=list)


def _quality(e: ModelEntry) -> float | None:
    return e.reasoning_accuracy_pct


def route(catalog: list[ModelEntry], req: RouteRequest) -> RouteDecision:
    eligible, rejected = [], {}
    for e in catalog:
        reasons = []
        if req.min_reasoning_accuracy_pct is not None:
            q = _quality(e)
            if q is None:
                reasons.append(
                    f"reasoning accuracy unmeasured"
                    + (f" (only alt-eval {e.alt_quality_pct}%, non-comparable)"
                       if e.alt_quality_pct is not None else ""))
            elif q < req.min_reasoning_accuracy_pct:
                reasons.append(f"reasoning {q}% < required {req.min_reasoning_accuracy_pct}%")
        if req.structured_required:
            if e.structured_valid_pct is None:
                reasons.append("structured validity unmeasured")
            elif e.structured_valid_pct < 100.0:
                reasons.append(f"structured validity {e.structured_valid_pct}% < 100%")
        if req.latency_budget_ms is not None:
            if e.total_latency_ms is None:
                if not req.allow_unknown_latency:
                    reasons.append("latency unmeasured, cannot promise budget")
            elif e.total_latency_ms > req.latency_budget_ms:
                reasons.append(
                    f"measured latency {e.total_latency_ms:.0f}ms > budget "
                    f"{req.latency_budget_ms:.0f}ms")
        if e.est_cost_usd(req.prompt_tokens, req.expected_output_tokens) is None \
                and not req.allow_unknown_price:
            reasons.append("price unmeasured, cannot rank by cost")
        (rejected.__setitem__(e.id, reasons) if reasons else eligible.append(e))

    def sort_key(e: ModelEntry):
        cost = e.est_cost_usd(req.prompt_tokens, req.expected_output_tokens)
        # Cheapest first; unknown price last. Latency breaks ties.
        return (cost is None, cost or 0.0, e.total_latency_ms or float("inf"))

    ranked = sorted(eligible, key=sort_key)
    chosen = ranked[0] if ranked else None

    explanation = []
    if chosen:
        cost = chosen.est_cost_usd(req.prompt_tokens, req.expected_output_tokens)
        explanation.append(
            f"chose {chosen.id}: cheapest eligible "
            f"(est ${cost:.6f} for {req.prompt_tokens}in/{req.expected_output_tokens}out tokens"
            + (f", measured latency {chosen.total_latency_ms:.0f}ms"
               if chosen.total_latency_ms else ", latency unmeasured") + ")")
        if len(ranked) > 1:
            explanation.append("fallback order: " + " -> ".join(e.id for e in ranked[1:]))
    else:
        explanation.append("no model satisfies all constraints; see rejected reasons")
    return RouteDecision(chosen=chosen, ranked=ranked, rejected=rejected,
                         explanation=explanation)
