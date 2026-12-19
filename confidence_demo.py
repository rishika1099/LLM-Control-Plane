"""Stage 5 demo: confidence and budget decisions on measured data.

The headline is uncomfortable on purpose: five unanimous chains from
the cheap model were right only a third of the time in Rishika's
calibration run, so the gateway escalates instead of trusting
agreement. The same unanimity from grok-4.3 was always right.
"""
from pipeline.confidence import assess, context_budget, plan_architecture
from pipeline.gateway import Gateway


def main():
    print("== Calibration: agreement is not confidence ==")
    for model in ("openai:gpt-4o-mini", "anthropic:claude-haiku-4-5",
                  "grok:grok-4.3", "openai:gpt-4o"):
        v = assess([42] * 5, model, threshold_pct=80)
        print(f"  {model:28s} 5/5 agree -> {v['decision']:10s} {v['reason']}")

    print("\n== Gateway: unanimous cheap answer escalates ==")
    gw = Gateway()
    code, r = gw.handle_chat(
        {"prompt": "hard arithmetic", "task": "reasoning",
         "sample_answers": [42] * 5, "confidence_threshold_pct": 80},
        api_key="demo-key")
    print(f"  HTTP {code}: routed to {r['escalated_from']}, answered by "
          f"{r['model']} (total cost ${r['cost_usd']:.6f}, both calls counted)")
    print(f"  why: {r['confidence']['reason']}")

    print("\n== Gateway: no calibrated target -> abstain, don't bluff ==")
    code, r = gw.handle_chat(
        {"prompt": "hard arithmetic", "task": "reasoning",
         "sample_answers": [42, 42, 42, 7, 9],
         "confidence_threshold_pct": 80}, api_key="demo-key")
    print(f"  HTTP {code}: abstained={r['abstained']} — "
          f"{r['confidence']['reason']}")

    print("\n== Architecture budget (Agent-Cost-Vs-Accuracy-Frontier) ==")
    for budget, floor in ((400, 65), (400, 80), (1200, 80)):
        plan = plan_architecture(token_budget=budget, min_accuracy_pct=floor)
        print(f"  budget {budget} tokens, >= {floor}% accuracy: "
              f"{plan['reason']}")

    print("\n== Context budget (LLM-Long-Context-Stress-Tests) ==")
    for tokens in (8000, 64000):
        advice = context_budget(tokens)
        print(f"  {tokens:6d} tokens -> {advice['recommendation']}: "
              f"{advice['reason']}")

    print("\nCaveat: calibration is 12 problems x 5 chains per model, so "
          "buckets are thin;\nthe policy refuses to calibrate on buckets "
          "with n < 3 and reports n with every decision.")


if __name__ == "__main__":
    main()
