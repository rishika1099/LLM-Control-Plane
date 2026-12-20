window.REPLAY = {
  "generated": "2026-08-23T09:11:25Z",
  "runtime_seconds": 9.32,
  "task": "How many metres taller is Mount Everest than the Eiffel Tower? Use the tools.",
  "studies": {
    "reproduction": {
      "recorded_model": "scripted-v1",
      "replayed_model": "scripted-v1",
      "recorded_steps": 3,
      "replayed_steps": 3,
      "first_divergence_index": null,
      "divergent_steps": 0,
      "total_aligned_steps": 3,
      "propagation_depth": 0,
      "served_from_recording": 3,
      "served_live": 0,
      "path_identical": true,
      "outcome_identical": true,
      "verdict": "identical",
      "recorded_answer": "Mount Everest is 8519 metres taller than the Eiffel Tower.",
      "replayed_answer": "Mount Everest is 8519 metres taller than the Eiffel Tower.",
      "steps": [
        {
          "index": 0,
          "status": "same",
          "recorded": {
            "tool": "search",
            "arguments": {
              "query": "mount everest height"
            },
            "result_hash": "a168f9301c2b1807"
          },
          "replayed": {
            "tool": "search",
            "arguments": {
              "query": "mount everest height"
            },
            "result_hash": "a168f9301c2b1807"
          }
        },
        {
          "index": 1,
          "status": "same",
          "recorded": {
            "tool": "search",
            "arguments": {
              "query": "eiffel tower height"
            },
            "result_hash": "3afa06c990ad2e82"
          },
          "replayed": {
            "tool": "search",
            "arguments": {
              "query": "eiffel tower height"
            },
            "result_hash": "3afa06c990ad2e82"
          }
        },
        {
          "index": 2,
          "status": "same",
          "recorded": {
            "tool": "calculator",
            "arguments": {
              "expression": "8849 - 330"
            },
            "result_hash": "f0a6eead2e3c918b"
          },
          "replayed": {
            "tool": "calculator",
            "arguments": {
              "expression": "8849 - 330"
            },
            "result_hash": "f0a6eead2e3c918b"
          }
        }
      ]
    },
    "model_swap": {
      "recorded_model": "scripted-v1",
      "replayed_model": "scripted-reordered",
      "recorded_steps": 3,
      "replayed_steps": 3,
      "first_divergence_index": 0,
      "divergent_steps": 4,
      "total_aligned_steps": 5,
      "propagation_depth": 5,
      "served_from_recording": 3,
      "served_live": 0,
      "path_identical": false,
      "outcome_identical": true,
      "verdict": "same outcome, different path",
      "recorded_answer": "Mount Everest is 8519 metres taller than the Eiffel Tower.",
      "replayed_answer": "Everest is 8519 m taller than the Eiffel Tower.",
      "steps": [
        {
          "index": 0,
          "status": "added",
          "recorded": null,
          "replayed": {
            "tool": "search",
            "arguments": {
              "query": "eiffel tower height"
            },
            "result_hash": "3afa06c990ad2e82"
          }
        },
        {
          "index": 1,
          "status": "same",
          "recorded": {
            "tool": "search",
            "arguments": {
              "query": "mount everest height"
            },
            "result_hash": "a168f9301c2b1807"
          },
          "replayed": {
            "tool": "search",
            "arguments": {
              "query": "mount everest height"
            },
            "result_hash": "a168f9301c2b1807"
          }
        },
        {
          "index": 2,
          "status": "added",
          "recorded": null,
          "replayed": {
            "tool": "calculator",
            "arguments": {
              "expression": "8849 - 330"
            },
            "result_hash": "f0a6eead2e3c918b"
          }
        },
        {
          "index": 3,
          "status": "removed",
          "recorded": {
            "tool": "search",
            "arguments": {
              "query": "eiffel tower height"
            },
            "result_hash": "3afa06c990ad2e82"
          },
          "replayed": null
        },
        {
          "index": 4,
          "status": "removed",
          "recorded": {
            "tool": "calculator",
            "arguments": {
              "expression": "8849 - 330"
            },
            "result_hash": "f0a6eead2e3c918b"
          },
          "replayed": null
        }
      ]
    },
    "regression": {
      "recorded_model": "scripted-v1",
      "replayed_model": "scripted-broken",
      "recorded_steps": 3,
      "replayed_steps": 2,
      "first_divergence_index": 1,
      "divergent_steps": 3,
      "total_aligned_steps": 4,
      "propagation_depth": 3,
      "served_from_recording": 1,
      "served_live": 1,
      "path_identical": false,
      "outcome_identical": false,
      "verdict": "diverged",
      "recorded_answer": "Mount Everest is 8519 metres taller than the Eiffel Tower.",
      "replayed_answer": "About 8549 metres taller.",
      "steps": [
        {
          "index": 0,
          "status": "same",
          "recorded": {
            "tool": "search",
            "arguments": {
              "query": "mount everest height"
            },
            "result_hash": "a168f9301c2b1807"
          },
          "replayed": {
            "tool": "search",
            "arguments": {
              "query": "mount everest height"
            },
            "result_hash": "a168f9301c2b1807"
          }
        },
        {
          "index": 1,
          "status": "removed",
          "recorded": {
            "tool": "search",
            "arguments": {
              "query": "eiffel tower height"
            },
            "result_hash": "3afa06c990ad2e82"
          },
          "replayed": null
        },
        {
          "index": 2,
          "status": "removed",
          "recorded": {
            "tool": "calculator",
            "arguments": {
              "expression": "8849 - 330"
            },
            "result_hash": "f0a6eead2e3c918b"
          },
          "replayed": null
        },
        {
          "index": 3,
          "status": "added",
          "recorded": null,
          "replayed": {
            "tool": "calculator",
            "arguments": {
              "expression": "8849 - 300"
            },
            "result_hash": "186ae1f984bd9f27"
          }
        }
      ]
    }
  },
  "live_reproduction": {
    "model": "local:Qwen2.5-1.5B-Instruct-4bit",
    "trials": 5,
    "path_reproduced": 5,
    "reproduction_rate": 1.0
  }
};
