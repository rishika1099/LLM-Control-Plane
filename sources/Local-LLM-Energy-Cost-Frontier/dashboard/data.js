window.SWEEP = {
  "generated": "2026-08-23T09:02:58+00:00",
  "runtime_seconds": 348.5,
  "power_sampler": null,
  "sampler_status": {
    "powermetrics": false,
    "battery": false
  },
  "energy_available": false,
  "cost_axis": "seconds_per_token",
  "rows": [
    {
      "config": "1.5B-4bit",
      "repo": "mlx-community/Qwen2.5-1.5B-Instruct-4bit",
      "speculative": null,
      "accuracy": 1.0,
      "n_problems": 12,
      "tokens_per_second": 91.94,
      "peak_memory_gb": 1.007,
      "mean_gen_tokens": 159.2,
      "seconds_per_token": 0.01088,
      "on_energy_frontier": false,
      "on_speed_frontier": true
    },
    {
      "config": "1.5B-8bit",
      "repo": "mlx-community/Qwen2.5-1.5B-Instruct-8bit",
      "speculative": null,
      "accuracy": 1.0,
      "n_problems": 12,
      "tokens_per_second": 53.85,
      "peak_memory_gb": 1.779,
      "mean_gen_tokens": 146.5,
      "seconds_per_token": 0.01857,
      "on_energy_frontier": false,
      "on_speed_frontier": false
    },
    {
      "config": "1.5B-bf16",
      "repo": "mlx-community/Qwen2.5-1.5B-Instruct-bf16",
      "speculative": null,
      "accuracy": 1.0,
      "n_problems": 12,
      "tokens_per_second": 26.77,
      "peak_memory_gb": 3.196,
      "mean_gen_tokens": 146.3,
      "seconds_per_token": 0.03736,
      "on_energy_frontier": false,
      "on_speed_frontier": false
    },
    {
      "config": "0.5B-4bit",
      "repo": "mlx-community/Qwen2.5-0.5B-Instruct-4bit",
      "speculative": null,
      "accuracy": 0.8333,
      "n_problems": 12,
      "tokens_per_second": 133.55,
      "peak_memory_gb": 0.359,
      "mean_gen_tokens": 186.1,
      "seconds_per_token": 0.00749,
      "on_energy_frontier": false,
      "on_speed_frontier": true
    },
    {
      "config": "1.5B-4bit+spec",
      "repo": "mlx-community/Qwen2.5-1.5B-Instruct-4bit",
      "speculative": "mlx-community/Qwen2.5-0.5B-Instruct-4bit",
      "accuracy": 1.0,
      "n_problems": 12,
      "tokens_per_second": 55.74,
      "peak_memory_gb": 1.291,
      "mean_gen_tokens": 161.5,
      "seconds_per_token": 0.01794,
      "on_energy_frontier": false,
      "on_speed_frontier": false
    }
  ],
  "fastest": "0.5B-4bit",
  "most_accurate": "1.5B-4bit",
  "energy_note": null
};
