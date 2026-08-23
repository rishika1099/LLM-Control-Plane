window.LADDER = {
  "generated": "2026-08-23T23:31:09Z",
  "runtime_seconds": 0.2,
  "n_layers": 3,
  "layer_sizes": [
    4096,
    2048,
    320
  ],
  "fp_accuracy": 0.9741,
  "bit_choices": [
    2,
    3,
    4,
    6,
    8,
    16
  ],
  "uniform": [
    {
      "bits": 12928,
      "accuracy": 0.9241,
      "assignment": [
        2,
        2,
        2
      ],
      "kind": "uniform"
    },
    {
      "bits": 19392,
      "accuracy": 0.9704,
      "assignment": [
        3,
        3,
        3
      ],
      "kind": "uniform"
    },
    {
      "bits": 25856,
      "accuracy": 0.9741,
      "assignment": [
        4,
        4,
        4
      ],
      "kind": "uniform"
    },
    {
      "bits": 38784,
      "accuracy": 0.9741,
      "assignment": [
        6,
        6,
        6
      ],
      "kind": "uniform"
    },
    {
      "bits": 51712,
      "accuracy": 0.9722,
      "assignment": [
        8,
        8,
        8
      ],
      "kind": "uniform"
    },
    {
      "bits": 103424,
      "accuracy": 0.9741,
      "assignment": [
        16,
        16,
        16
      ],
      "kind": "uniform"
    }
  ],
  "mixed_frontier": [
    {
      "bits": 12928,
      "accuracy": 0.9241,
      "assignment": [
        2,
        2,
        2
      ],
      "kind": "mixed"
    },
    {
      "bits": 14848,
      "accuracy": 0.9278,
      "assignment": [
        2,
        2,
        8
      ],
      "kind": "mixed"
    },
    {
      "bits": 14976,
      "accuracy": 0.9333,
      "assignment": [
        2,
        3,
        2
      ],
      "kind": "mixed"
    },
    {
      "bits": 15296,
      "accuracy": 0.9352,
      "assignment": [
        2,
        3,
        3
      ],
      "kind": "mixed"
    },
    {
      "bits": 15616,
      "accuracy": 0.9481,
      "assignment": [
        2,
        3,
        4
      ],
      "kind": "mixed"
    },
    {
      "bits": 16256,
      "accuracy": 0.9519,
      "assignment": [
        2,
        3,
        6
      ],
      "kind": "mixed"
    },
    {
      "bits": 17344,
      "accuracy": 0.9556,
      "assignment": [
        3,
        2,
        3
      ],
      "kind": "mixed"
    },
    {
      "bits": 17664,
      "accuracy": 0.9593,
      "assignment": [
        2,
        4,
        4
      ],
      "kind": "mixed"
    },
    {
      "bits": 19392,
      "accuracy": 0.9704,
      "assignment": [
        3,
        3,
        3
      ],
      "kind": "mixed"
    },
    {
      "bits": 21440,
      "accuracy": 0.9759,
      "assignment": [
        3,
        4,
        3
      ],
      "kind": "mixed"
    }
  ],
  "comparisons": [
    {
      "uniform_bits": 12928,
      "uniform_acc": 0.9241,
      "mixed_acc": 0.9241,
      "mixed_assignment": [
        2,
        2,
        2
      ],
      "gain": 0.0
    },
    {
      "uniform_bits": 19392,
      "uniform_acc": 0.9704,
      "mixed_acc": 0.9704,
      "mixed_assignment": [
        3,
        3,
        3
      ],
      "gain": 0.0
    },
    {
      "uniform_bits": 25856,
      "uniform_acc": 0.9741,
      "mixed_acc": 0.9759,
      "mixed_assignment": [
        3,
        4,
        3
      ],
      "gain": 0.0018
    },
    {
      "uniform_bits": 38784,
      "uniform_acc": 0.9741,
      "mixed_acc": 0.9759,
      "mixed_assignment": [
        3,
        4,
        3
      ],
      "gain": 0.0018
    },
    {
      "uniform_bits": 51712,
      "uniform_acc": 0.9722,
      "mixed_acc": 0.9759,
      "mixed_assignment": [
        3,
        4,
        3
      ],
      "gain": 0.0037
    },
    {
      "uniform_bits": 103424,
      "uniform_acc": 0.9741,
      "mixed_acc": 0.9759,
      "mixed_assignment": [
        3,
        4,
        3
      ],
      "gain": 0.0018
    }
  ],
  "best_gain": {
    "uniform_bits": 51712,
    "uniform_acc": 0.9722,
    "mixed_acc": 0.9759,
    "mixed_assignment": [
      3,
      4,
      3
    ],
    "gain": 0.0037
  },
  "avg_bits_per_layer": [
    2.3,
    2.9,
    3.8
  ],
  "smallest_mixed": {
    "bits": 21440,
    "accuracy": 0.9759,
    "assignment": [
      3,
      4,
      3
    ],
    "kind": "mixed"
  },
  "smallest_uniform": {
    "bits": 25856,
    "accuracy": 0.9741,
    "assignment": [
      4,
      4,
      4
    ],
    "kind": "uniform"
  },
  "size_saving_at_matched_acc_pct": 17.1,
  "match_threshold": 0.9731,
  "n_evaluated": 179
};
