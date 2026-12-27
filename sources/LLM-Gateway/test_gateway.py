import sqlite3
import threading
import unittest
from unittest.mock import patch

import gateway as gw
from coordination import Coordinator


class StateTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.state = Coordinator(capacity=2, ttl=5, lease=2, clock=lambda: self.now)
        self.addCleanup(self.state.db.close)

    def test_refill(self):
        self.assertTrue(self.state.allow("a", 2, 1))
        self.now = 0.25
        self.assertFalse(self.state.allow("a", 2, 1))
        self.now = 0.5
        self.assertTrue(self.state.allow("a", 2, 1))

    def test_stale_owner_cannot_publish_or_release_new_claim(self):
        _, first = self.state.claim("a")
        self.assertEqual(self.state.claim("a"), (None, None))
        self.now = 2
        _, second = self.state.claim("a")
        self.state.finish("a", first, {"old": True})
        self.assertEqual(self.state.claim("a"), (None, None))
        self.state.finish("a", second, {"new": True})
        self.assertEqual(self.state.claim("a"), ({"new": True}, None))

    def test_capacity_and_expiry(self):
        for i in range(3):
            self.now = i
            _, owner = self.state.claim(str(i))
            self.state.finish(str(i), owner, {"id": i})
        self.assertIsNotNone(self.state.claim("0")[1])
        self.assertEqual(self.state.claim("1")[0], {"id": 1})
        self.now = 7
        self.assertIsNotNone(self.state.claim("2")[1])


class GatewayTests(unittest.TestCase):
    def setUp(self):
        state = Coordinator()
        self.addCleanup(state.db.close)
        settings = patch.multiple(gw, STATE=state, METRICS=gw.Metrics(),
                                  BREAKERS={k: gw.CircuitBreaker() for k in gw.BACKENDS},
                                  API_KEYS=dict.fromkeys(["a", "b"], {"rate_per_s": 0, "burst": 10}))
        settings.start()
        self.addCleanup(settings.stop)
        backend = patch.object(gw, "call_backend", return_value={
            "text": "ok", "tokens_in": 2, "tokens_out": 1, "cost": 0.01})
        self.backend = backend.start()
        self.addCleanup(backend.stop)

    def chat(self, prompt="Hello", model="small-fast", key="a"):
        return gw.handle_chat({"prompt": prompt, "model": model}, key)

    def test_exact_cache_scope(self):
        self.chat()
        self.assertTrue(self.chat(model="auto")[1]["cached"])
        self.chat(key="b")
        self.chat(model="large-smart")
        self.chat("hello")
        self.chat("Hello ")
        self.assertEqual(self.backend.call_count, 5)

    def test_bad_requests(self):
        self.assertEqual(self.chat(key="invalid")[0], 401)
        for value in [None, [], " ", "\ud800"]:
            self.assertEqual(self.chat(value)[0], 400)
        self.assertEqual(self.chat(model=[])[0], 400)
        self.backend.assert_not_called()

    def test_fallback_does_not_poison_cache(self):
        ok = self.backend.return_value
        self.backend.side_effect = [RuntimeError()] * 3 + [ok, ok]
        self.assertEqual(self.chat(model="large-smart")[1]["model"], "small-fast")
        self.assertEqual(self.chat(model="large-smart")[1]["model"], "large-smart")

    def test_open_fallback_is_skipped(self):
        for breaker in gw.BREAKERS.values():
            for _ in range(gw.BREAKER_THRESHOLD):
                breaker.record(breaker.admit(), False)
        self.assertEqual(self.chat(model="large-smart")[0], 503)
        self.backend.assert_not_called()

    def test_one_probe_and_stale_success(self):
        breaker = gw.BREAKERS["small-fast"]
        stale = breaker.admit()
        for _ in range(gw.BREAKER_THRESHOLD):
            breaker.record(breaker.admit(), False)
        breaker.record(stale, True)
        self.assertIsNone(breaker.admit())
        breaker.opened_at -= 3
        probe = breaker.admit()
        self.assertIsNotNone(probe)
        self.assertIsNone(breaker.admit())
        breaker.record(probe, True)
        self.assertIsNotNone(breaker.admit())

    def test_overload_releases_lease(self):
        with patch.dict(gw.SLOTS, {"small-fast": threading.BoundedSemaphore(0)}):
            self.assertEqual(self.chat()[0], 503)
        self.assertEqual(self.chat()[0], 200)

    def test_state_failure_rejects_traffic(self):
        with patch.object(gw.STATE, "allow", side_effect=sqlite3.OperationalError()):
            self.assertEqual(self.chat()[0], 503)
        self.backend.assert_not_called()
