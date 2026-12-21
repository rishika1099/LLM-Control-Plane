# LLM Gateway

What happens to a client's quota when you add a second gateway? This project runs two Python HTTP servers and measures how shared state changes admission, duplicate inference and failure recovery. The default experiments use simulated models and require only Python 3.9+.

## High-level design

Applications send a prompt to one chat API. The gateway enforces a shared quota, selects a model and returns the answer with the serving model and token usage. A cache hit avoids inference entirely.

```mermaid
flowchart LR
    app["Client application"] -->|POST /v1/chat| api["LLM Gateway"]
    api -->|Answer and usage| app
    api <-->|Quota, cache, leases| state[("Shared SQLite")]
    api -->|Cache miss with lease| router{"Selected target"}
    router -->|Short or explicit| small["Small model"]
    router -->|Long or explicit| large["Large model"]
    large -.->|Fallback| small
    ops["Benchmark runner"] -->|GET /metrics| api
    classDef core fill:#183553,color:#fff,stroke:#183553
    classDef data fill:#dcf4ed,color:#065c50,stroke:#087869
    class api core
    class state data
```

The gateway resolves the requested model before looking up a cached answer. Only the replica holding the lease sends the prompt to the selected backend. The default backend runs locally. The optional live benchmark sends prompts to external providers.

[Read the high-level design](docs/high-level-design.md) for the request sequence, failure boundaries and a proposed multi-host deployment.

## Reproduce the comparison

```bash
python3 experiment.py
python3 -m unittest -v
python3 run_experiments.py
```

[The replica experiment](experiment.py) starts two processes on ephemeral loopback ports. It sends 24 identical concurrent requests, alternating between the replicas. One API key has 12 tokens and zero refill. Each configuration starts cold with failures disabled. The script checks these results and exits with an error on any mismatch.

| State placement | HTTP 200 | HTTP 429 | Backend calls | Cache hits |
|---|---:|---:|---:|---:|
| Separate SQLite files | 24 | 0 | 2 | 22 |
| Shared SQLite file | 12 | 12 | 1 | 11 |

With independent buckets, adding a replica doubled the effective quota. Sharing the bucket preserved the limit. Sharing the cache and an ownership lease also let both replicas reuse one result. The client distributes traffic in this experiment. There is no separate proxy to install.

## Replica architecture

![Architecture showing two replicas sharing quota, cached responses and inference leases](docs/architecture.svg)

## Try the API

```bash
python3 gateway.py --port 8811
```

From another terminal, repeat the POST to see a cache hit.

```bash
curl -s http://127.0.0.1:8811/v1/chat \
  -H 'x-api-key: demo-key' -H 'content-type: application/json' \
  -d '{"prompt":"Explain a quorum in one sentence.","model":"auto"}'
curl -s http://127.0.0.1:8811/metrics
```

The default server keeps state in memory. To run two replicas manually, start each command in a separate terminal from the same folder, after stopping the standalone server.

```bash
python3 gateway.py --port 8811 --state gateway.db
python3 gateway.py --port 8812 --state gateway.db
```

A successful response includes `text`, the actual serving `model`, and `usage` with input and output tokens. A hit adds `cached: true` and retains the original usage. Only successful upstream calls add to the cost estimate. The demo key allows a burst of 400 and refills at 200 requests per second. Each valid request consumes one token, including hits.

## Request path and failure policy

1. [The gateway](gateway.py) authenticates the key and validates the JSON object. It rejects empty prompts and prompts over 60,000 characters. An explicit model selects a target. With `auto` or no model, prompts over 400 characters go to `large-smart` and shorter prompts go to `small-fast`.
2. [The coordinator](coordination.py) debits the quota in a short write transaction. A second transaction looks up the cache and claims a miss atomically. The cache identity includes the tenant, routed model, provider mapping and exact prompt. Case and whitespace can change code or instructions.
3. The lease owner calls the model outside the transaction. Other callers poll with increasing delays for about two seconds, then return 503 if still waiting. A crashed owner leaves a lease that expires after 10 seconds in simulation or 90 seconds in live mode. A later request can take over. An expired owner cannot overwrite a newer result. Slow calls can outlive their leases, so duplicate billing remains possible.
4. Each process has 16 concurrent calls per model. A busy or open target skips to fallback when available. A failed call gets at most two retries per target. Five consecutive failures open the local circuit for two seconds. One probe tests recovery. Only `large-smart` can fall back to `small-fast`. A fallback response never enters the primary cache.
5. Each replica exposes its own counters, the last 25 traces and latency percentiles over up to 4,096 recent handled requests at `/metrics`. Collect counters from both processes. Averaging their p95 values would give a misleading fleet percentile.

| HTTP status | Meaning |
|---|---|
| 400 / 413 | Invalid input or invalid body size |
| 401 / 429 | Invalid key or depleted bucket |
| 502 | Backend attempts exhausted |
| 503 | Busy target, open circuit, pending inference or unavailable coordinator |

## Simulated outage

[The load test](run_experiments.py) drives 1,200 HTTP requests at concurrency 16 against one process. It raises the burst to 1,200 to isolate backend behavior. Halfway through, the failure probability on the large model rises from 2% to 47%.

One local run served **1,200 HTTP 200 responses**, with 42 retries, 185 fallback decisions and 180 breaker rejections. The client measured 592.6 requests/s. Server p50 was 17.31 ms and p95 was 71.26 ms. The hit rate was 26.9%. These are whole-run observations. Scheduling and fault timing change the numbers. A successful fallback can deliver a lower-capability answer.

The runner writes `results/simulated.json`. The [dashboard](dashboard/index.html) displays the separate historical [live benchmark](results/results.json). To run a new paid benchmark, configure `OPENAI_API_KEY` and `ANTHROPIC_API_KEY` and run `python3 run_real.py`. This sends synthetic prompts to external providers and replaces the live results and dashboard data.

## Scaling limits

SQLite in WAL mode gives processes on one host a common transaction boundary. Each database has one writer at a time. Hits and follower polls also take the writer lock. A storage error returns 503 to preserve the quota. The cache holds up to 1,024 responses with a 120-second TTL and evicts the earliest expiry first. Expiry prevents reuse, while physical cleanup occurs on later writes. File mode persists responses in plaintext. Use synthetic inputs and keep the database private.

At 16 slots and an assumed 50 ms per call, one replica can sustain at most about 320 calls/s to that target before accounting for retries and overhead. Two replicas double the slot budget. Provider-wide concurrency therefore needs a shared limit if the provider caps parallel calls. For multiple hosts, move quota and lease operations to an atomic shared service, partition by tenant, and repeat the comparison under network failures. Keep provider calls outside the transaction.

This is a loopback lab. The HTTP server still creates a thread per connection. Before exposing it externally, bound connections and request deadlines, provision private credentials and restrict metrics and the fault injection routes.
