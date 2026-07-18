# LLM Inference Profiler

Profiles an LLM serving stack across the axes that actually matter in production:

- Time to first token (TTFT) and inter-token latency (ITL)
- Prefill vs decode time split
- Tokens per second (throughput)
- GPU memory (weights + KV cache + activations)
- Impact of batch size, context length, quantization (FP16 / INT8 / INT4), and KV caching on vs off
- Quality tradeoff per precision (task-level accuracy proxy)

## How it works

`profiler.py` defines a `Backend` interface with one method, `measure(config)`, returning a
`RequestProfile`. Two implementations:

- `SimulatedBackend`: an analytical performance model of a 7B decoder on an A100-class GPU
  (compute-bound prefill, bandwidth-bound decode, KV cache growth, quantization speedups).
  Runs anywhere, deterministic under a seed. This is what the experiments use by default.
- `HTTPBackend` (stub): points at any OpenAI-compatible server (vLLM, TGI, Ollama,
  llama.cpp server) and derives the same metrics from streaming timestamps. Swap it in to
  profile real hardware without touching the experiment code.

`run_experiments.py` sweeps precision, batch size, context length, and KV cache on/off,
then writes `results/results.json` plus `dashboard/data.js` for the dashboard.

## Run

```bash
python3 run_experiments.py
open dashboard/index.html
```

## Headline finding (simulated run)

INT4 cuts weight memory by 75% and raises decode throughput by roughly 2.4x vs FP16,
but costs about 4 accuracy points on the math-reasoning task slice, the largest quality
regression of any slice. INT8 is nearly free quality-wise and still saves half the memory.
