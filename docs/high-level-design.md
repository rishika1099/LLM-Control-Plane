# LLM Gateway high-level design

The gateway gives clients one synchronous chat API while controlling two separate resources. A tenant quota limits incoming demand. A model concurrency limit protects each backend from too many simultaneous calls. A cache hit consumes quota but uses no model slot.

## System boundaries

| Component | Responsibility | State it owns |
| --- | --- | --- |
| Client | Choose a replica and submit a prompt with an API key | Request and optional model preference |
| Gateway replica | Validate input, enforce policy, route requests and handle failures | Model slots, breaker state, counters and recent traces |
| SQLite coordinator | Serialize quota debits and select one owner for each cache miss | Per-key buckets, cached answers and expiring leases |
| Model backend | Generate an answer and report token usage | Provider-specific inference capacity |
| Benchmark runner | Generate traffic and read each replica's metrics | Experiment results |

The two-process experiment uses client-side round robin. Either replica can serve the next request because both read the same database file. Both must use the same quota policy and model mapping.

## What happens when two requests arrive together?

Suppose two clients use the same key, prompt and model. Both have enough quota. The first replica to claim the miss calls the backend. The other waits for the answer without using a model slot.

```mermaid
sequenceDiagram
    participant C as Clients
    participant A as Replica A
    participant S as Shared state
    participant B as Replica B
    participant M as Model
    C->>A: Chat request
    A->>S: Debit quota, then claim miss
    S-->>A: Owner token
    A->>M: Run inference
    C->>B: Identical request
    B->>S: Debit quota, then check cache
    S-->>B: Lease already held
    M-->>A: Answer and usage
    A->>S: Publish if still owner and release lease
    A-->>C: Answer
    B->>S: Check cache again
    S-->>B: Cached answer
    B-->>C: Answer with cached flag
```

This sequence assumes the selected model succeeds within the follower's wait budget. A fallback answer goes only to the original caller. The waiting replica can then claim the miss and try the requested model again.

## Failure boundaries

| Failure | Caller experience | Design trade-off |
| --- | --- | --- |
| Quota exhausted | 429 even on a cache hit | Predictable per-key admission across replicas |
| Owner exits during inference | A follower can time out with 503. A future request can reclaim an expired lease. | Recovery requires no permanent leader. The provider may still charge for the abandoned call. |
| Large model unavailable | The gateway can return a small-model answer and identifies the serving model. | Availability improves at a possible cost to answer quality. |
| Coordinator unavailable | 503, including when a result cannot be published | Quota enforcement takes priority over availability. A completed inference can still incur cost. |
| Host fails | Both replicas and their shared state become unavailable | The local experiment has one host failure boundary. |

## Proposed multi-host deployment

This diagram describes a future deployment. The [runnable version](../README.md#replica-architecture) uses loopback HTTP and a single local SQLite file.

```mermaid
flowchart TB
    clients["Applications"] --> edge["TLS load balancer"]
    edge --> a["Gateway on host A"]
    edge --> b["Gateway on host B"]
    a <-->|Atomic operations| store[("Shared coordination service")]
    b <-->|Atomic operations| store
    a -->|Inference| providers["Model providers"]
    b -->|Inference| providers
    metrics["Metrics collector"] -->|Scrape| a
    metrics -->|Scrape| b
    metrics --> dashboard["Dashboards and alerts"]
```

1. **Distribute traffic.** Terminate TLS, limit connection counts and remove unhealthy replicas from rotation. Keep the public chat endpoint separate from private metrics and fault injection controls.
2. **Move coordination off the host.** Use a service such as Redis with atomic scripts for token debits, lease acquisition and conditional publication. Keep each tenant's related keys on the same shard. Test failover for lost debits and duplicate owners before relying on the quota.
3. **Bound provider usage.** Add a provider-wide concurrency budget. With 16 local slots per model, ten replicas could otherwise make 160 simultaneous calls to one model. Adding replicas alone cannot raise a provider's limit.
4. **Measure the impact.** Compare successful throughput, p95 latency, duplicate calls and fallback rate under the same workload. Merge latency histograms across replicas. Track throttled requests separately so fast rejections cannot hide slow successful responses.

The first migration test should replay the [24-request experiment](../experiment.py) across hosts. With a burst of 12 and no refill, expect 12 admitted requests, 12 rejections and one successful inference under healthy conditions. Then repeat while terminating the lease owner and measure recovery time and duplicate calls separately.
