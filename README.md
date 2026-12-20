> **Archived.** This project is now part of [LLM-Routing-Guards-And-Calibration-Pipeline](https://github.com/rishika1099/LLM-Routing-Guards-And-Calibration-Pipeline), where it is developed further. Its code, results and history are in [`sources/LLM-Gateway`](https://github.com/rishika1099/LLM-Routing-Guards-And-Calibration-Pipeline/tree/main/sources/LLM-Gateway).

# LLM Gateway

> **These results are REAL.** Measured 2026-08-16 15:59: the gateway proxied
> **60 live requests** to real backends (gpt-4o-mini, claude-haiku-4-5) at concurrency 6.
> A 45% brownout was injected on the expensive backend; the gateway issued 5 retries
> and still served every request (0 errors surfaced). Reproduce with:
> `set -a; source ../real-benchmark/keys.env; set +a && python3 run_real.py`


A production-style gateway between applications and multiple LLM backends, written with
the Python standard library only, so it actually runs anywhere. This is a real HTTP
server, not a simulation: the load test drives it over localhost sockets.

## Request flow

```
Client
  -> Authentication (API key)
  -> Prompt validation (size, banned content)
  -> Semantic cache (normalized-prompt hash, TTL)
  -> Model router (explicit model, or auto by prompt length)
  -> Rate limiter (token bucket per key)
  -> Inference backend (simulated latency + failure injection)
  -> Retries with backoff, then fallback model
  -> Circuit breaker (opens after consecutive backend failures)
  -> Cost tracking + token accounting
  -> Trace log (per-request spans)
  -> Response
```

## Features implemented in `gateway.py`

- Unified `POST /v1/chat` API over heterogeneous backends
- API-key auth, per-key token-bucket rate limiting (429 on exhaustion)
- Exact-match semantic cache with TTL and hit accounting
- Retries with exponential backoff, fallback to a secondary model
- Circuit breaker per backend (open after 5 consecutive failures, half-open probe)
- Cost and token accounting per key and per model
- `GET /metrics` endpoint exposing everything the dashboard shows
- Per-request traces with stage timings (auth, cache, backend, total)

## Load test

`run_experiments.py` boots the gateway on a local port, replays 1,200 requests with a
realistic repeat distribution (so the cache has something to do) and a mid-run backend
brownout (so retries, fallbacks, and the breaker all fire), then scrapes `/metrics`
and writes the dashboard data.

## Run

```bash
python3 run_experiments.py     # boots gateway, load-tests it, writes results
open dashboard/index.html

# or run the gateway standalone:
python3 gateway.py --port 8811
curl -X POST localhost:8811/v1/chat -H "x-api-key: demo-key" \
     -d '{"prompt": "hello"}'
```

## Evaluate against a real model

`providers.py` (vendored, standard-library only) is a unified adapter for
**OpenAI, Anthropic (Claude), Google Gemini, and xAI (Grok)**. Set the relevant
key and the simulated backend can be swapped for a live model:

```bash
export ANTHROPIC_API_KEY=sk-ant-...   # or OPENAI_API_KEY / GEMINI_API_KEY / XAI_API_KEY
python3 -c "from providers import chat; print(chat('anthropic','claude-sonnet-5','Say hi'))"
```

The simulated path remains the default so the repo runs with zero cost and no keys.
Real calls hit paid third-party APIs; nothing contacts a network unless you pass a
provider explicitly.
