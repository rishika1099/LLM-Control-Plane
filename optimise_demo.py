"""Stage 2 demo: optimise gates against three workload profiles.

    python3 optimise_demo.py
"""
import random

from pipeline.optimise import evaluate_workload

rng = random.Random(7)
# Synthetic length stream for the bucketing DP, labelled as such; the
# measured stream in the repo had 282 distinct lengths over 4,000 requests.
LENGTHS = [max(12, int(rng.gauss(140, 70))) for _ in range(4000)]

PROFILES = [
    ("Hosted API feature (the gateway's current world)",
     {"hosted_api": True}),
    ("Self-hosted 1.5B on Apple silicon (the measured regime)",
     {"hosted_api": False, "model_params_b": 1.5,
      "size_reduction_needed": True, "request_lengths": LENGTHS,
      "seq_len": 8192, "alloc_sigma_mb": 20}),
    ("Self-hosted, cheap draft available (speculation's regime)",
     {"hosted_api": False, "model_params_b": 70, "spec_alpha": 0.8,
      "spec_c": 0.1, "request_lengths": LENGTHS, "alloc_sigma_mb": 5,
      "memory_goal": "capacity"}),
]


def main():
    for label, profile in PROFILES:
        report = evaluate_workload(profile)
        print(f"\n=== {label} ===")
        for d in report["decisions"]:
            print(f"  {d['decision']:>13}  {d['gate']}")
            print(f"                 {d['reason']}")
        print(f"  summary: {report['summary']}")


if __name__ == "__main__":
    main()
