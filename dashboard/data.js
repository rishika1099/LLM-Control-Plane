window.FRAG = {
  "generated": "2026-08-26T01:46:20Z",
  "runtime_seconds": 29.7,
  "hardware": "Apple M4, PyTorch MPS backend",
  "torch_version": "2.13.0",
  "measured_not_simulated": true,
  "workload": {
    "mean_big_mb": 64.0,
    "small_mb": 8.0,
    "working_set": 16,
    "steps": 300,
    "live_payload_mb": 128.0,
    "cap_fraction": 0.35,
    "tight_cap_fraction": 0.125
  },
  "cliff": [
    {
      "spread": 0,
      "reserved_mb": 1024.45,
      "reserved_spread_mb": 0.0,
      "distinct_sizes": 1,
      "n_seeds": 3
    },
    {
      "spread": 4,
      "reserved_mb": 1024.45,
      "reserved_spread_mb": 0.0,
      "distinct_sizes": 135,
      "n_seeds": 3
    },
    {
      "spread": 8,
      "reserved_mb": 1024.45,
      "reserved_spread_mb": 0.0,
      "distinct_sizes": 188,
      "n_seeds": 3
    },
    {
      "spread": 12,
      "reserved_mb": 1024.45,
      "reserved_spread_mb": 0.0,
      "distinct_sizes": 212,
      "n_seeds": 3
    },
    {
      "spread": 13,
      "reserved_mb": 1024.45,
      "reserved_spread_mb": 0.0,
      "distinct_sizes": 217,
      "n_seeds": 3
    },
    {
      "spread": 14,
      "reserved_mb": 1365.7833333333333,
      "reserved_spread_mb": 1023.9999999999998,
      "distinct_sizes": 223,
      "n_seeds": 3
    },
    {
      "spread": 16,
      "reserved_mb": 1365.7833333333333,
      "reserved_spread_mb": 1023.9999999999998,
      "distinct_sizes": 233,
      "n_seeds": 3
    },
    {
      "spread": 20,
      "reserved_mb": 1707.1166666666666,
      "reserved_spread_mb": 1023.9999999999998,
      "distinct_sizes": 234,
      "n_seeds": 3
    },
    {
      "spread": 24,
      "reserved_mb": 2048.45,
      "reserved_spread_mb": 0.0,
      "distinct_sizes": 240,
      "n_seeds": 3
    },
    {
      "spread": 32,
      "reserved_mb": 2048.45,
      "reserved_spread_mb": 0.0,
      "distinct_sizes": 249,
      "n_seeds": 3
    }
  ],
  "threshold_spread_mb": 14,
  "baseline_reserved_mb": 1024.45,
  "peak_reserved_mb": 2048.45,
  "fix": [
    {
      "spread": 16,
      "varied_reserved_mb": 1365.7833333333333,
      "bucketed_reserved_mb": 1024.45,
      "roundup_pct": 25.63,
      "distinct_varied": 233,
      "distinct_bucketed": 4,
      "saved_mb": 341.33333333333326
    },
    {
      "spread": 24,
      "varied_reserved_mb": 2048.45,
      "bucketed_reserved_mb": 1024.45,
      "roundup_pct": 25.81,
      "distinct_varied": 240,
      "distinct_bucketed": 5,
      "saved_mb": 1023.9999999999998
    },
    {
      "spread": 32,
      "varied_reserved_mb": 2048.45,
      "bucketed_reserved_mb": 1024.45,
      "roundup_pct": 24.56,
      "distinct_varied": 249,
      "distinct_bucketed": 5,
      "saved_mb": 1023.9999999999998
    }
  ],
  "bucket_mb": 32.0,
  "ceiling": {
    "varied": {
      "useful_mb": 1128.0,
      "tensors_fit": 141,
      "reserved_at_oom_mb": 1419.1166666666668,
      "cap_mb": 1515.5,
      "all_oomed": true,
      "example_error": "MPS backend out of memory (MPS allocated: 1.41 GiB, other allocations: 464.00 KiB, max allowed: 1.48 GiB). Tried to allocate 75.48 MiB on shared pool. Use PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.0 to disab"
    },
    "bucketed": {
      "useful_mb": 1152.0,
      "tensors_fit": 144,
      "reserved_at_oom_mb": 1419.1166666666668,
      "cap_mb": 1515.5,
      "all_oomed": true,
      "example_error": "MPS backend out of memory (MPS allocated: 1.38 GiB, other allocations: 464.00 KiB, max allowed: 1.48 GiB). Tried to allocate 128.00 MiB on shared pool. Use PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.0 to disa"
    }
  },
  "capacity_gap_mb": 24.0,
  "capacity_gap_pct": 2.13,
  "verdict": {
    "size_spread_doubles_reserved": true,
    "bucketing_recovers_it": true,
    "costs_real_capacity": false
  }
};
