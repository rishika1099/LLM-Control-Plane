window.DEADLOCK = {
  "generated": "2026-08-23T22:46:54Z",
  "runtime_seconds": 0.0,
  "n_scenarios": 5,
  "detector_accuracy": 1.0,
  "n_detectors": 4,
  "scenarios": {
    "healthy": {
      "events": [
        {
          "t": 0,
          "agent": "A",
          "kind": "work",
          "payload": "task1:fetch"
        },
        {
          "t": 1,
          "agent": "A",
          "kind": "done",
          "payload": "task1:fetch"
        },
        {
          "t": 2,
          "agent": "B",
          "kind": "work",
          "payload": "task1:parse"
        },
        {
          "t": 3,
          "agent": "B",
          "kind": "done",
          "payload": "task1:parse"
        },
        {
          "t": 4,
          "agent": "C",
          "kind": "work",
          "payload": "task1:write"
        },
        {
          "t": 5,
          "agent": "C",
          "kind": "done",
          "payload": "task1:write"
        },
        {
          "t": 6,
          "agent": "C",
          "kind": "write",
          "payload": "state:result=42"
        }
      ],
      "happens_before": [
        [
          0,
          1
        ],
        [
          2,
          3
        ],
        [
          4,
          5
        ],
        [
          5,
          6
        ]
      ],
      "findings": [],
      "expected": null,
      "detected_correctly": true
    },
    "deadlock": {
      "events": [
        {
          "t": 0,
          "agent": "A",
          "kind": "request",
          "payload": "lock:X"
        },
        {
          "t": 1,
          "agent": "A",
          "kind": "grant",
          "payload": "lock:X"
        },
        {
          "t": 2,
          "agent": "B",
          "kind": "request",
          "payload": "lock:Y"
        },
        {
          "t": 3,
          "agent": "B",
          "kind": "grant",
          "payload": "lock:Y"
        },
        {
          "t": 4,
          "agent": "A",
          "kind": "request",
          "payload": "lock:Y"
        },
        {
          "t": 5,
          "agent": "A",
          "kind": "wait",
          "payload": "lock:Y held by B"
        },
        {
          "t": 6,
          "agent": "B",
          "kind": "request",
          "payload": "lock:X"
        },
        {
          "t": 7,
          "agent": "B",
          "kind": "wait",
          "payload": "lock:X held by A"
        }
      ],
      "happens_before": [
        [
          0,
          1
        ],
        [
          0,
          1
        ],
        [
          2,
          3
        ],
        [
          2,
          3
        ],
        [
          1,
          4
        ],
        [
          4,
          5
        ],
        [
          3,
          6
        ],
        [
          6,
          7
        ]
      ],
      "findings": [
        {
          "fired": true,
          "pathology": "deadlock (cyclic wait)",
          "evidence": "A -> B -> A",
          "fix": "impose a global lock-acquisition order, or add a wait-for-graph deadlock check that aborts and retries one agent"
        }
      ],
      "expected": "deadlock",
      "detected_correctly": true
    },
    "livelock": {
      "events": [
        {
          "t": 0,
          "agent": "A",
          "kind": "wait",
          "payload": "yield to B (retry)"
        },
        {
          "t": 1,
          "agent": "B",
          "kind": "wait",
          "payload": "yield to A (retry)"
        },
        {
          "t": 2,
          "agent": "A",
          "kind": "wait",
          "payload": "yield to B (retry)"
        },
        {
          "t": 3,
          "agent": "B",
          "kind": "wait",
          "payload": "yield to A (retry)"
        },
        {
          "t": 4,
          "agent": "A",
          "kind": "wait",
          "payload": "yield to B (retry)"
        },
        {
          "t": 5,
          "agent": "B",
          "kind": "wait",
          "payload": "yield to A (retry)"
        },
        {
          "t": 6,
          "agent": "A",
          "kind": "wait",
          "payload": "yield to B (retry)"
        },
        {
          "t": 7,
          "agent": "B",
          "kind": "wait",
          "payload": "yield to A (retry)"
        },
        {
          "t": 8,
          "agent": "A",
          "kind": "wait",
          "payload": "yield to B (retry)"
        },
        {
          "t": 9,
          "agent": "B",
          "kind": "wait",
          "payload": "yield to A (retry)"
        },
        {
          "t": 10,
          "agent": "A",
          "kind": "wait",
          "payload": "yield to B (retry)"
        },
        {
          "t": 11,
          "agent": "B",
          "kind": "wait",
          "payload": "yield to A (retry)"
        }
      ],
      "happens_before": [
        [
          0,
          2
        ],
        [
          1,
          3
        ],
        [
          2,
          4
        ],
        [
          3,
          5
        ],
        [
          4,
          6
        ],
        [
          5,
          7
        ],
        [
          6,
          8
        ],
        [
          7,
          9
        ],
        [
          8,
          10
        ],
        [
          9,
          11
        ]
      ],
      "findings": [
        {
          "fired": true,
          "pathology": "livelock",
          "evidence": "12 mutual yields, 0 work/done events",
          "fix": "add randomised backoff so the agents do not keep deferring in lockstep, or elect a single leader to break the symmetry"
        }
      ],
      "expected": "livelock",
      "detected_correctly": true
    },
    "duplicate": {
      "events": [
        {
          "t": 0,
          "agent": "A",
          "kind": "work",
          "payload": "task7:process"
        },
        {
          "t": 1,
          "agent": "B",
          "kind": "work",
          "payload": "task7:process"
        },
        {
          "t": 2,
          "agent": "A",
          "kind": "done",
          "payload": "task7:process"
        },
        {
          "t": 3,
          "agent": "B",
          "kind": "done",
          "payload": "task7:process"
        },
        {
          "t": 4,
          "agent": "A",
          "kind": "work",
          "payload": "task8:process"
        },
        {
          "t": 5,
          "agent": "A",
          "kind": "done",
          "payload": "task8:process"
        }
      ],
      "happens_before": [
        [
          0,
          1
        ],
        [
          0,
          2
        ],
        [
          1,
          3
        ],
        [
          2,
          4
        ],
        [
          4,
          5
        ]
      ],
      "findings": [
        {
          "fired": true,
          "pathology": "duplicated work",
          "evidence": "task7:process completed by A, B",
          "fix": "add a claim/lease step before work so a task is assigned to exactly one agent, or route tasks through a single dispatcher"
        }
      ],
      "expected": "duplicate",
      "detected_correctly": true
    },
    "lost_update": {
      "events": [
        {
          "t": 0,
          "agent": "A",
          "kind": "read",
          "payload": "state:count=0"
        },
        {
          "t": 1,
          "agent": "B",
          "kind": "read",
          "payload": "state:count=0"
        },
        {
          "t": 2,
          "agent": "A",
          "kind": "write",
          "payload": "state:count=1"
        },
        {
          "t": 3,
          "agent": "B",
          "kind": "write",
          "payload": "state:count=1"
        },
        {
          "t": 4,
          "agent": "C",
          "kind": "read",
          "payload": "state:count=1"
        }
      ],
      "happens_before": [
        [
          0,
          2
        ],
        [
          1,
          3
        ]
      ],
      "findings": [
        {
          "fired": true,
          "pathology": "lost update",
          "evidence": "A, B both wrote after reading 'state:count=0'",
          "fix": "use a compare-and-swap / version check on writes, or serialise writes through a single owner of the shared state"
        }
      ],
      "expected": "lost update",
      "detected_correctly": true
    }
  }
};
