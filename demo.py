"""End-to-end demo: benchmark catalog -> router -> gateway, over real HTTP.

    python3 demo.py
"""
import json
import threading
import urllib.request

from pipeline.catalog import build_catalog
from pipeline.gateway import Gateway, MockBackend, make_server


def post(port, body, key="demo-key"):
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "X-API-Key": key})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def main():
    catalog = build_catalog()
    print("=== Stage 1: measured catalog (from your benchmark + router results) ===")
    for e in catalog:
        price = (f"${e.price_in_per_mtok}/${e.price_out_per_mtok} per Mtok"
                 if e.price_in_per_mtok is not None else "price unmeasured")
        lat = f"{e.total_latency_ms:.0f}ms" if e.total_latency_ms else "latency unmeasured"
        qual = (f"reasoning {e.reasoning_accuracy_pct}%"
                if e.reasoning_accuracy_pct is not None
                else f"alt-eval {e.alt_quality_pct}% (non-comparable)")
        print(f"  {e.id:28s} {qual:38s} {lat:18s} {price}")

    # Inject an outage on the model the router would pick first for the
    # reasoning request, to exercise fallback.
    gw = Gateway(catalog=catalog, backend=MockBackend(fail_models={"openai:gpt-4o"}))
    server = make_server(gw, port=0)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"\n=== Stages 2-3: router + gateway on :{port} "
          f"(openai:gpt-4o outage injected) ===")

    cases = [
        ("Cheap classification, no quality floor",
         {"prompt": "Classify this ticket: password reset loop", "task": "classification"}),
        ("Reasoning, >=95% accuracy, 2s budget (only gpt-4o qualifies, and it's down)",
         {"prompt": "A train travels...", "task": "reasoning",
          "min_reasoning_accuracy_pct": 95, "latency_budget_ms": 2000}),
        ("Same reasoning request, no latency budget (fallback should fire)",
         {"prompt": "A train travels... (retry)", "task": "reasoning",
          "min_reasoning_accuracy_pct": 95}),
        ("Structured extraction, must be valid JSON",
         {"prompt": "Extract name/date/amount as JSON", "task": "extraction",
          "structured_required": True, "min_reasoning_accuracy_pct": 90}),
        ("Impossible: >=99% accuracy within 500ms",
         {"prompt": "Prove it fast", "task": "reasoning",
          "min_reasoning_accuracy_pct": 99, "latency_budget_ms": 500}),
        ("Repeat of case 1 (cache hit)",
         {"prompt": "Classify this ticket: password reset loop", "task": "classification"}),
    ]
    for label, body in cases:
        code, r = post(port, body)
        print(f"\n-- {label}\n   HTTP {code}", end="")
        if code == 200:
            print(f"  model={r['model']} cost=${r['cost_usd']:.6f} "
                  f"reported_latency={r['reported_latency_ms']}ms cache_hit={r['cache_hit']}")
            for line in r["trace"]["route_explanation"]:
                print(f"   route: {line}")
            attempts = r["trace"]["attempts"]
            if len(attempts) > 1 or (attempts and not attempts[0]["ok"]):
                print(f"   attempts: {attempts}")
        else:
            print(f"  {r.get('error')}")
            for mid, reasons in r.get("trace", {}).get("rejected", {}).items():
                print(f"   rejected {mid}: {'; '.join(reasons)}")

    code, r = post(port, {"prompt": "hi"}, key="wrong-key")
    print(f"\n-- Bad API key\n   HTTP {code}  {r.get('error')}")

    with urllib.request.urlopen(f"http://127.0.0.1:{port}/metrics") as resp:
        m = json.loads(resp.read())
    print("\n=== /metrics ===")
    print(json.dumps({k: v for k, v in m.items() if k != "traces"}, indent=2))
    server.shutdown()


if __name__ == "__main__":
    main()
