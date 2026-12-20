import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.optimise import (evaluate_workload, gate_early_exit,
                               gate_fragmentation, gate_local_variant,
                               gate_speculative_decoding,
                               optimal_buckets, speculative_speedup)


class SpeculativeTests(unittest.TestCase):
    def test_measured_regime_disables(self):
        d = gate_speculative_decoding()  # alpha=0.541, c=0.433 measured
        self.assertEqual(d["decision"], "disable")
        self.assertLess(max(d["predicted"]["speedup_by_gamma"].values()), 1.15)

    def test_cheap_draft_enables(self):
        d = gate_speculative_decoding(alpha=0.8, c=0.1)
        self.assertEqual(d["decision"], "enable")
        self.assertGreater(speculative_speedup(0.8, 0.1, 4), 2.0)

    def test_hosted_api_disables(self):
        self.assertEqual(gate_speculative_decoding(hosted_api=True)["decision"],
                         "disable")


class GateTests(unittest.TestCase):
    def test_early_exit_small_model_disabled_large_unmeasured(self):
        self.assertEqual(gate_early_exit(1.5)["decision"], "disable")
        self.assertEqual(gate_early_exit(70)["decision"], "measure_first")

    def test_fragmentation_footprint_vs_capacity(self):
        self.assertEqual(gate_fragmentation(20, "footprint")["decision"], "enable")
        self.assertEqual(gate_fragmentation(20, "capacity")["decision"], "disable")
        self.assertEqual(gate_fragmentation(5, "footprint")["decision"], "disable")


class BucketingTests(unittest.TestCase):
    def test_dp_beats_naive_and_pad_to_max(self):
        rng = random.Random(7)
        lengths = [max(12, int(rng.gauss(140, 70))) for _ in range(4000)]
        best = min((optimal_buckets(lengths, k)[1], k) for k in range(1, 9))
        naive = len(set(lengths)) * 800
        pad_max = optimal_buckets(lengths, 1)[1]
        self.assertLess(best[0], naive)
        self.assertLess(best[0], pad_max)

    def test_boundaries_cover_max(self):
        boundaries, _, _ = optimal_buckets([10, 20, 30, 100], 2)
        self.assertEqual(boundaries[-1], 100)
        self.assertEqual(len(boundaries), 2)


class LocalVariantTests(unittest.TestCase):
    def pick(self, **kw):
        d = gate_local_variant(**kw)
        return d["decision"], (d["predicted"] or {}).get("variant")

    def test_default_mac_budget_picks_the_build_the_benchmark_runs(self):
        decision, variant = self.pick(memory_gb=16)
        self.assertEqual((decision, variant), ("enable", "1.5B-4bit"))
        repo = gate_local_variant(memory_gb=16)["predicted"]["repo"]
        self.assertIn(repo, [m["model"] for m in _mac_models()])

    def test_tight_memory_falls_back_to_small_model(self):
        self.assertEqual(self.pick(memory_gb=1.2), ("enable", "0.5B-4bit"))

    def test_nothing_fits_routes_to_hosted(self):
        self.assertEqual(self.pick(memory_gb=0.3), ("disable", None))

    def test_first_token_limit_flips_to_8bit(self):
        # 4-bit took 1069 ms to the first token at 512 tokens; 8-bit 752 ms.
        self.assertEqual(
            self.pick(memory_gb=16, max_ttft_ms=800, prompt_tokens=500),
            ("enable", "1.5B-8bit"))
        self.assertEqual(
            self.pick(memory_gb=16, max_ttft_ms=800, prompt_tokens=200),
            ("enable", "1.5B-4bit"))

    def test_unmeasured_latency_is_not_assumed(self):
        d = gate_local_variant(memory_gb=16, max_ttft_ms=800,
                               prompt_tokens=2000)
        self.assertEqual(d["decision"], "disable")
        self.assertIn("not measured", d["predicted"]["rejected"]["1.5B-4bit"])
        d = gate_local_variant(memory_gb=1.2, max_ttft_ms=5000)
        self.assertEqual(d["decision"], "disable")

    def test_energy_never_invented(self):
        d = gate_local_variant(memory_gb=16)
        self.assertIsNone(d["predicted"]["energy_per_token"])
        self.assertFalse(d["evidence"]["energy"]["measured"])

    def test_no_budget_or_hosted(self):
        self.assertEqual(self.pick()[0], "measure_first")
        self.assertEqual(self.pick(memory_gb=16, hosted_api=True)[0],
                         "disable")

    def test_sweep_agrees_with_speculative_gate(self):
        v = gate_local_variant(memory_gb=16)["evidence"]["variants"]
        self.assertLess(v["1.5B-4bit+spec"]["sweep"]["tokens_per_second"],
                        v["1.5B-4bit"]["sweep"]["tokens_per_second"])
        self.assertEqual(gate_speculative_decoding()["decision"], "disable")


def _mac_models():
    from pipeline.common_bench import COMMON_MODELS
    return [m for m in COMMON_MODELS if m["provider"] == "local"]


class WorkloadTests(unittest.TestCase):
    def test_hosted_profile_mostly_disabled(self):
        report = evaluate_workload({"hosted_api": True})
        by_gate = {d["gate"]: d["decision"] for d in report["decisions"]}
        self.assertEqual(by_gate["speculative_decoding"], "disable")
        self.assertEqual(by_gate["mixed_precision"], "disable")
        self.assertEqual(by_gate["kv_cache_optimisation"], "external")
        self.assertEqual(len(report["decisions"]), 9)


if __name__ == "__main__":
    unittest.main()
