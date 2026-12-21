"""Single-host coordination. Never hold a transaction during inference."""

import json
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager


class Coordinator:
    def __init__(self, path=":memory:", capacity=1024, ttl=120, lease=10, clock=time.time):
        self.clock = clock
        self.capacity = capacity
        self.ttl = ttl
        self.lease = lease
        self.lock = threading.Lock()
        self.db = sqlite3.connect(path, isolation_level=None, check_same_thread=False,
                                  timeout=1)
        self.db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS buckets (
                tenant TEXT PRIMARY KEY, tokens REAL, updated REAL
            );
            CREATE TABLE IF NOT EXISTS cache (
                id TEXT PRIMARY KEY, response TEXT, expires REAL
            );
            CREATE INDEX IF NOT EXISTS expiry ON cache(expires);
            CREATE TABLE IF NOT EXISTS leases (
                id TEXT PRIMARY KEY, owner TEXT, expires REAL
            );
            CREATE INDEX IF NOT EXISTS deadline ON leases(expires);
        """)

    @contextmanager
    def write(self):
        with self.lock, self.db:
            self.db.execute("BEGIN IMMEDIATE")
            yield self.db, self.clock()

    def allow(self, tenant, rate, burst):
        with self.write() as (db, now):
            row = db.execute("SELECT tokens, updated FROM buckets WHERE tenant=?",
                             (tenant,)).fetchone()
            tokens, updated = row or (burst, now)
            now = max(now, updated)
            tokens = min(burst, tokens + (now - updated) * rate)
            if tokens < 1:
                return False
            db.execute("INSERT OR REPLACE INTO buckets VALUES (?, ?, ?)",
                       (tenant, tokens - 1, now))
            return True

    def claim(self, key):
        """Return (cached response, owner token). Both absent means wait."""
        with self.write() as (db, now):
            row = db.execute("SELECT response FROM cache WHERE id=? AND expires>?",
                             (key, now)).fetchone()
            if row:
                return json.loads(row[0]), None
            db.execute("DELETE FROM leases WHERE expires<=?", (now,))
            owner = uuid.uuid4().hex
            inserted = db.execute("INSERT OR IGNORE INTO leases VALUES (?, ?, ?)",
                                  (key, owner, now + self.lease))
            return None, owner if inserted.rowcount else None

    def finish(self, key, owner, response=None):
        with self.write() as (db, now):
            removed = db.execute("DELETE FROM leases WHERE id=? AND owner=? AND expires>?",
                                 (key, owner, now))
            if not removed.rowcount or response is None:
                return
            db.execute("DELETE FROM cache WHERE expires<=?", (now,))
            db.execute("INSERT OR REPLACE INTO cache VALUES (?, ?, ?)",
                       (key, json.dumps(response), now + self.ttl))
            db.execute("""DELETE FROM cache WHERE id IN (
                SELECT id FROM cache ORDER BY expires DESC LIMIT -1 OFFSET ?
            )""", (self.capacity,))
