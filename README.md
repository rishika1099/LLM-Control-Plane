# LLM Gateway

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
