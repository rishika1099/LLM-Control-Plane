# Joules per Token

The accuracy-versus-cost frontier for running a small LLM locally on Apple silicon.
Almost every local-inference benchmark reports tokens per second; the axis that
actually decides what runs on a laptop or a phone is energy, and hardly anyone
measures it. This harness measures it, and reports accuracy, throughput, memory, and
energy on the same footing so you can see which configurations are genuinely on the
frontier and which are strictly dominated.

## What it measures

Five configurations of Qwen2.5 (4-bit, 8-bit, bf16, a 0.5B model, and 4-bit with
speculative decoding), each on a fixed 12-problem arithmetic set with exact-match
grading, instrumented for:

- **accuracy** on the fixed task
- **throughput** in tokens per second
- **peak memory** via `mx.get_peak_memory()`
- **energy** per token, when a power sampler is available

## Results on this machine

| Config | Accuracy | Tokens/s | Peak memory | Frontier |
|---|---|---|---|---|
| 1.5B-4bit | 100% | 91.9 | 1.01 GB | on frontier |
| 1.5B-8bit | 100% | 53.9 | 1.78 GB | dominated |
| 1.5B-bf16 | 100% | 26.8 | 3.20 GB | dominated |
| 0.5B-4bit | 83% | 133.6 | 0.36 GB | on frontier |
| 1.5B-4bit+spec | 100% | 55.7 | 1.29 GB | dominated |

Two findings the tokens-per-second ranking alone would hide:

- **Speculative decoding was net-negative.** A 0.5B draft on the 1.5B target dropped
  throughput from 92 to 56 tok/s. On short arithmetic generations the draft is
  rejected often enough that its overhead is not repaid. Speculative decoding is not
  free, and whether it helps depends on the workload.
- **4-bit quantisation is free on this task.** 8-bit and bf16 match 4-bit's accuracy
  while using more memory and running slower, so they are strictly dominated.

## The energy column, and why it may be empty

Energy is measured, never estimated, so the harness refuses to report a number it
cannot actually observe. The primary instrument is `powermetrics`, which reads SoC
package power but needs root. The unprivileged fallback reads battery discharge via
`ioreg`, which is only meaningful off AC (on AC the instantaneous amperage is zero).
Every measured generation is bracketed by idle baselines that are subtracted, and a
run whose two baselines disagree beyond a tolerance is discarded, because that means
the thermal state moved under it.

To populate the energy column:

```bash
sudo python3 run_sweep.py        # powermetrics path, real SoC joules
```

or run on battery for the unprivileged `ioreg` path. Without either, the throughput
and memory frontiers are still real and complete; only the energy column waits.

## Running it

```bash
pip install -r requirements.txt
python3 run_sweep.py                 # throughput, memory, accuracy (+ energy if available)
python3 -m http.server 8936 --directory dashboard
```

## Layout

```
run_sweep.py              the sweep, one row per configuration
jpt/
  power.py                powermetrics and battery samplers, with idle baselines
  bench.py                the instrumented single generation
  task.py                 the fixed arithmetic accuracy task
  report.py               Pareto-frontier detection, sweep.json, dashboard/data.js
dashboard/                self-contained, no build step, no CDN
```
