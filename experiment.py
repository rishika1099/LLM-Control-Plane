"""Compare independent and shared state using two real HTTP server processes."""

import json
import multiprocessing
import tempfile
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import gateway
from coordination import Coordinator


def replica(path, ready):
    gateway.STATE.db.close()
    gateway.STATE = Coordinator(path)
    gateway.API_KEYS["demo-key"] = {"rate_per_s": 0, "burst": 12}
    gateway.API_KEYS["check"] = {"rate_per_s": 0, "burst": 2}
    for spec in gateway.BACKENDS.values():
        spec["fail_p"] = 0
    with gateway.GatewayServer(("127.0.0.1", 0), gateway.Handler) as server:
        ready.send(server.server_port)
        server.serve_forever()


def request(port, model=None, key="demo-key"):
    url = f"http://127.0.0.1:{port}"
    if model:
        data = json.dumps({"prompt": "What is a quorum?", "model": model}).encode()
        url = urllib.request.Request(url + "/v1/chat", data, {"x-api-key": key})
    else:
        url += "/metrics"
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc)


def compare(shared):
    ctx = multiprocessing.get_context("spawn")
    processes, ports = [], []
    with tempfile.TemporaryDirectory() as tmp:
        try:
            for i in range(2):
                path = str(Path(tmp) / ("gateway.db" if shared else f"{i}.db"))
                reader, writer = ctx.Pipe(duplex=False)
                process = ctx.Process(target=replica, args=(path, writer))
                process.start()
                processes.append(process)
                writer.close()
                with reader:
                    if not reader.poll(10):
                        raise TimeoutError("replica did not start")
                    ports.append(reader.recv())

            with ThreadPoolExecutor(24) as pool:
                results = list(pool.map(lambda p: request(p, "large-smart"), ports * 12))
            statuses = Counter(status for status, _ in results)
            metrics = [request(port)[1] for port in ports]
            calls = sum(m["per_model"]["large-smart"]["calls"] for m in metrics)
            hits = sum(m["cache_hits"] for m in metrics)
            print("shared" if shared else "independent",
                  f"200={statuses[200]} 429={statuses[429]} calls={calls} hits={hits}")
            expected = 1 if shared else 2
            if (statuses[200], statuses[429], calls, hits) != (
                    12 * expected, 24 - 12 * expected, expected, 11 * expected):
                raise AssertionError("quota or duplicate suppression failed")
            for port, model in zip(ports, gateway.BACKENDS):
                status, response = request(port, model, "check")
                if status != 200 or response.get("model") != model or response.get("cached"):
                    raise AssertionError("unexpected cache reuse")
        finally:
            for process in processes:
                process.terminate()
                process.join()


if __name__ == "__main__":
    compare(False)
    compare(True)
