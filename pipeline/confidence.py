"""Stage 5 — decide confidence and budget, from measured results.

Three of Rishika's repos meet here, and their findings are less
comfortable than the usual story:

- LLM-Self-Consistency-Calibration: agreement is NOT confidence in
  general. Unanimous (5/5) chains were right 33.3% of the time for
  gpt-4o-mini (ECE 46.7) but 100% for grok-4.3 (ECE 6.7). So the
  policy below looks up the *per-model* measured calibration bucket
  for the observed agreement, and treats an unmeasured model or an
  unmeasured bucket as unknown — never as confident.
- Agent-Cost-Vs-Accuracy-Frontier: architecture choice is a budget
  question. self-consistency is most accurate (81.25%) and least
  efficient (0.734 success/1k tokens); plan-execute gets 68.75% at
  348.8 tokens. `plan_architecture` picks the cheapest measured
  architecture meeting an accuracy floor inside a token budget, or
  says infeasible with the frontier as evidence.
- LLM-Long-Context-Stress-Tests: needle retrieval was 100% at every
  depth and distractor count up to 16k tokens for all three models,
  so at that scale the context decision is about cost/latency, not
  accuracy. Beyond 16k nothing was measured, and this module says
  so instead of extrapolating a lost-in-the-middle curve.
- Underspecified-Question-Detector: when sampled answers to a short open
  question scatter, the question is often vague rather than hard. Answer
  entropy told the 15 vague questions from the 15 clear ones at AUC 0.90.
  `clarify_advice` suggests asking the user instead of escalating. It is
  advice only: the cutoff was picked on the same 30 questions.
"""
import json
import math
import re
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
_RESULTS = json.loads((DATA / "confidence_results.json").read_text())
CALIBRATION = _RESULTS["calibration"]
ARCHITECTURES = _RESULTS["architectures"]
LONG_CONTEXT = _RESULTS["long_context"]
AMBIGUITY = _RESULTS["ambiguity"]
PROVENANCE = _RESULTS["provenance"]
CLARIFY_TASKS = {"chat"}  # the detector was measured on short open questions


MIN_BUCKET_N = 3  # buckets thinner than this are anecdotes, not calibration


def assess(samples: list, model_id: str,
           threshold_pct: float | None = None) -> dict:
    """Agreement across sampled answers -> calibrated decision.

    Returns decision in {answer, escalate, abstain, unmeasured}:
    - answer: measured bucket accuracy meets the threshold
    - escalate: measured, but below threshold (a better-calibrated
      model may still answer)
    - abstain: measured below threshold and caller has no escalation
      target (gateway decides; here it is reported as escalate)
    - unmeasured: this model, or this agreement bucket for it, was
      never measured — agreement alone must not be read as confidence
    """
    if not samples:
        return {"decision": "unmeasured", "reason": "no samples supplied",
                "agreement_pct": None, "calibrated_accuracy_pct": None,
                "majority_answer": None, "model": model_id}
    counts = Counter(str(s) for s in samples)
    majority, votes = counts.most_common(1)[0]
    agreement = round(100.0 * votes / len(samples), 1)
    base = {"model": model_id, "majority_answer": majority,
            "votes": votes, "samples": len(samples),
            "agreement_pct": agreement}
    entry = CALIBRATION.get(model_id)
    if entry is None:
        return {**base, "decision": "unmeasured",
                "calibrated_accuracy_pct": None,
                "reason": f"no calibration measured for {model_id}; "
                          "agreement is not evidence of correctness"}
    bucket = entry["buckets"].get(str(int(agreement))) \
        if agreement == int(agreement) else None
    if bucket is None:
        return {**base, "decision": "unmeasured",
                "calibrated_accuracy_pct": None,
                "reason": f"agreement {agreement}% bucket unmeasured for "
                          f"{model_id} (measured: "
                          f"{sorted(entry['buckets'], key=int)}%)"}
    if bucket["n"] < MIN_BUCKET_N:
        return {**base, "decision": "unmeasured",
                "calibrated_accuracy_pct": None, "bucket_n": bucket["n"],
                "reason": f"agreement {agreement:.0f}% bucket for "
                          f"{model_id} has n={bucket['n']} "
                          f"(< {MIN_BUCKET_N}); too thin to calibrate on"}
    calibrated = bucket["accuracy_pct"]
    out = {**base, "calibrated_accuracy_pct": calibrated,
           "bucket_n": bucket["n"], "ece_pct": entry["ece_pct"]}
    if threshold_pct is None or calibrated >= threshold_pct:
        out["decision"] = "answer"
        out["reason"] = (f"{agreement:.0f}% agreement on {model_id} was "
                         f"right {calibrated}% of the time "
                         f"(n={bucket['n']}, ECE {entry['ece_pct']})")
    else:
        out["decision"] = "escalate"
        out["reason"] = (f"{agreement:.0f}% agreement on {model_id} was "
                         f"right only {calibrated}% of the time "
                         f"(n={bucket['n']}, ECE {entry['ece_pct']}), "
                         f"below the {threshold_pct}% threshold")
    return out


def escalation_target(ranked_model_ids: list[str], samples: list,
                      threshold_pct: float, exclude: str) -> str | None:
    """Next ranked model whose *measured* calibration clears the bar
    at the same observed agreement. Unmeasured models are skipped:
    escalating to an unknown is not an escalation."""
    for mid in ranked_model_ids:
        if mid == exclude:
            continue
        verdict = assess(samples, mid, threshold_pct)
        if verdict["decision"] == "answer":
            return mid
    return None


def plan_architecture(token_budget: float | None = None,
                      min_accuracy_pct: float | None = None) -> dict:
    """Cheapest measured architecture meeting the accuracy floor
    inside the token budget — or infeasible, with reasons per option."""
    options = []
    for name, a in ARCHITECTURES.items():
        reasons = []
        if min_accuracy_pct is not None and a["accuracy_pct"] < min_accuracy_pct:
            reasons.append(f"accuracy {a['accuracy_pct']}% < "
                           f"{min_accuracy_pct}% floor")
        if token_budget is not None and a["avg_tokens"] > token_budget:
            reasons.append(f"{a['avg_tokens']} avg tokens > "
                           f"{token_budget} budget")
        options.append({"architecture": name, **a,
                        "feasible": not reasons, "rejected_because": reasons})
    feasible = [o for o in options if o["feasible"]]
    if not feasible:
        return {"feasible": False, "chosen": None, "options": options,
                "reason": "no measured architecture meets both the "
                          "accuracy floor and the token budget; "
                          "raise one of them"}
    chosen = min(feasible, key=lambda o: o["avg_tokens"])
    return {"feasible": True, "chosen": chosen, "options": options,
            "reason": f"{chosen['architecture']}: cheapest feasible at "
                      f"{chosen['avg_tokens']} avg tokens, "
                      f"{chosen['accuracy_pct']}% measured accuracy "
                      f"({chosen['success_per_1k_tokens']} success/1k tokens)"}


def context_budget(context_tokens: int) -> dict:
    """What the long-context measurements do and do not license."""
    limit = LONG_CONTEXT["max_measured_tokens"]
    if context_tokens <= limit:
        return {"within_measured_range": True,
                "recommendation": "stuff",
                "reason": f"needle retrieval was "
                          f"{LONG_CONTEXT['needle_accuracy_pct_all_models_all_depths']:.0f}% "
                          f"at every depth/distractor count up to {limit} "
                          "tokens, so at this size the choice is "
                          "cost/latency, not accuracy"}
    return {"within_measured_range": False,
            "recommendation": "retrieve",
            "reason": f"{context_tokens} tokens is beyond the {limit}-token "
                      "measured range; accuracy there is unmeasured, so "
                      "retrieve the relevant slice instead of assuming "
                      "the model will find it in the middle"}


def _answer_key(answer) -> str:
    """Underspecified-Question-Detector's equivalence step: "1945" and
    "in 1945." count as one answer. The cutoff was measured with it."""
    a = str(answer).lower().strip().rstrip(".")
    a = re.sub(r"^(the|a|an|in|it is|it's|around|about|approximately)\s+",
               "", a)
    nums = re.findall(r"-?\d[\d,\.]*", a)
    if nums:
        return "num:" + nums[0].replace(",", "")
    return " ".join(re.sub(r"[^a-z0-9 ]", "", a).split()[:4])


def answer_entropy(samples: list) -> float:
    """Entropy of the answer groups, scaled to 0..1 by the sample count."""
    groups = Counter(_answer_key(s) for s in samples)
    n = sum(groups.values())
    if n <= 1:
        return 0.0
    h = -sum(c / n * math.log(c / n) for c in groups.values())
    return h / math.log(n)


def clarify_advice(samples: list, task: str = "chat") -> dict | None:
    """Should the caller ask the user what they meant? Advice only."""
    if not samples or len(samples) < 2:
        return None
    a = AMBIGUITY
    h = round(answer_entropy(samples), 3)
    out = {"entropy": h, "threshold": a["entropy_threshold"],
           "samples": len(samples)}
    if task not in CLARIFY_TASKS:
        return {**out, "suggest": False,
                "reason": f"measured only on short open questions; for a "
                          f"{task} task, disagreement more likely means the "
                          "question is hard, so escalate instead"}
    suggest = h >= a["entropy_threshold"]
    reason = (f"answer entropy {h} vs cutoff {a['entropy_threshold']}: "
              f"this cutoff separated vague from clear questions with AUC "
              f"{a['auc']} on {a['questions']} questions, the same ones it "
              "was chosen on")
    if suggest and len(samples) < a["samples_per_question"]:
        reason += (f"; with {len(samples)} samples any disagreement passes "
                   f"it (it was measured with {a['samples_per_question']})")
    return {**out, "suggest": suggest, "reason": reason}
