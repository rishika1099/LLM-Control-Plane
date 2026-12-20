window.STORMS = {
  "generated": "2026-08-23T18:24:16Z",
  "runtime_seconds": 2.14,
  "n_requests": 4000,
  "distinct_lengths": 282,
  "length_min": 12,
  "length_max": 325,
  "length_mean": 208.1,
  "histogram": {
    "counts": [
      1,
      0,
      9,
      6,
      21,
      38,
      54,
      59,
      39,
      40,
      52,
      23,
      50,
      50,
      57,
      72,
      135,
      141,
      167,
      175,
      154,
      129,
      126,
      122,
      112,
      122,
      96,
      109,
      76,
      118,
      209,
      309,
      343,
      334,
      201,
      142,
      70,
      31,
      5,
      3
    ],
    "edges": [
      12.0,
      19.8,
      27.6,
      35.5,
      43.3,
      51.1,
      59.0,
      66.8,
      74.6,
      82.4,
      90.2,
      98.1,
      105.9,
      113.7,
      121.5,
      129.4,
      137.2,
      145.0,
      152.8,
      160.7,
      168.5,
      176.3,
      184.2,
      192.0,
      199.8,
      207.6,
      215.5,
      223.3,
      231.1,
      238.9,
      246.8,
      254.6,
      262.4,
      270.2,
      278.1,
      285.9,
      293.7,
      301.5,
      309.4,
      317.2,
      325.0
    ]
  },
  "cost_model": {
    "recompile_ms": 800.0,
    "per_pad_token_ms": 0.02
  },
  "no_bucketing": {
    "buckets": 282,
    "padding_tokens": 0.0,
    "recompile_ms": 225600.0,
    "padding_ms": 0.0,
    "total_ms": 225600.0
  },
  "pad_to_max": {
    "buckets": 1,
    "padding_tokens": 467597.0,
    "recompile_ms": 800.0,
    "padding_ms": 9351.9,
    "total_ms": 10151.9
  },
  "sweep": {
    "optimal": [
      {
        "k": 1,
        "buckets": 1,
        "padding_tokens": 467597.0,
        "recompile_ms": 800.0,
        "padding_ms": 9351.9,
        "total_ms": 10151.9,
        "boundaries": [
          325
        ]
      },
      {
        "k": 2,
        "buckets": 2,
        "padding_tokens": 249972.0,
        "recompile_ms": 1600.0,
        "padding_ms": 4999.4,
        "total_ms": 6599.4,
        "boundaries": [
          200,
          325
        ]
      },
      {
        "k": 3,
        "buckets": 3,
        "padding_tokens": 160081.0,
        "recompile_ms": 2400.0,
        "padding_ms": 3201.6,
        "total_ms": 5601.6,
        "boundaries": [
          181,
          275,
          325
        ]
      },
      {
        "k": 4,
        "buckets": 4,
        "padding_tokens": 121550.0,
        "recompile_ms": 3200.0,
        "padding_ms": 2431.0,
        "total_ms": 5631.0,
        "boundaries": [
          162,
          215,
          279,
          325
        ]
      },
      {
        "k": 5,
        "buckets": 5,
        "padding_tokens": 99037.0,
        "recompile_ms": 4000.0,
        "padding_ms": 1980.7,
        "total_ms": 5980.7,
        "boundaries": [
          98,
          170,
          219,
          279,
          325
        ]
      },
      {
        "k": 6,
        "buckets": 6,
        "padding_tokens": 81170.0,
        "recompile_ms": 4800.0,
        "padding_ms": 1623.4,
        "total_ms": 6423.4,
        "boundaries": [
          98,
          169,
          213,
          262,
          284,
          325
        ]
      },
      {
        "k": 7,
        "buckets": 7,
        "padding_tokens": 68510.0,
        "recompile_ms": 5600.0,
        "padding_ms": 1370.2,
        "total_ms": 6970.2,
        "boundaries": [
          98,
          155,
          181,
          219,
          262,
          284,
          325
        ]
      },
      {
        "k": 8,
        "buckets": 8,
        "padding_tokens": 59806.0,
        "recompile_ms": 6400.0,
        "padding_ms": 1196.1,
        "total_ms": 7596.1,
        "boundaries": [
          98,
          155,
          181,
          215,
          253,
          272,
          292,
          325
        ]
      },
      {
        "k": 9,
        "buckets": 9,
        "padding_tokens": 52718.0,
        "recompile_ms": 7200.0,
        "padding_ms": 1054.4,
        "total_ms": 8254.4,
        "boundaries": [
          98,
          150,
          174,
          200,
          230,
          257,
          274,
          292,
          325
        ]
      },
      {
        "k": 10,
        "buckets": 10,
        "padding_tokens": 46925.0,
        "recompile_ms": 8000.0,
        "padding_ms": 938.5,
        "total_ms": 8938.5,
        "boundaries": [
          77,
          122,
          155,
          179,
          202,
          230,
          257,
          274,
          292,
          325
        ]
      },
      {
        "k": 11,
        "buckets": 11,
        "padding_tokens": 42709.0,
        "recompile_ms": 8800.0,
        "padding_ms": 854.2,
        "total_ms": 9654.2,
        "boundaries": [
          77,
          113,
          150,
          170,
          191,
          215,
          240,
          262,
          276,
          293,
          325
        ]
      },
      {
        "k": 12,
        "buckets": 12,
        "padding_tokens": 38892.0,
        "recompile_ms": 9600.0,
        "padding_ms": 777.8,
        "total_ms": 10377.8,
        "boundaries": [
          77,
          112,
          147,
          162,
          179,
          202,
          230,
          253,
          267,
          279,
          295,
          325
        ]
      },
      {
        "k": 13,
        "buckets": 13,
        "padding_tokens": 35433.0,
        "recompile_ms": 10400.0,
        "padding_ms": 708.7,
        "total_ms": 11108.7,
        "boundaries": [
          77,
          112,
          147,
          162,
          179,
          197,
          215,
          237,
          257,
          271,
          282,
          296,
          325
        ]
      },
      {
        "k": 14,
        "buckets": 14,
        "padding_tokens": 32565.0,
        "recompile_ms": 11200.0,
        "padding_ms": 651.3,
        "total_ms": 11851.3,
        "boundaries": [
          72,
          98,
          124,
          147,
          162,
          179,
          197,
          215,
          237,
          257,
          271,
          282,
          296,
          325
        ]
      },
      {
        "k": 15,
        "buckets": 15,
        "padding_tokens": 29870.0,
        "recompile_ms": 12000.0,
        "padding_ms": 597.4,
        "total_ms": 12597.4,
        "boundaries": [
          72,
          98,
          124,
          147,
          162,
          179,
          197,
          215,
          231,
          250,
          262,
          272,
          283,
          296,
          325
        ]
      },
      {
        "k": 16,
        "buckets": 16,
        "padding_tokens": 27932.0,
        "recompile_ms": 12800.0,
        "padding_ms": 558.6,
        "total_ms": 13358.6,
        "boundaries": [
          72,
          98,
          124,
          145,
          157,
          169,
          181,
          197,
          215,
          231,
          250,
          262,
          272,
          283,
          296,
          325
        ]
      }
    ],
    "uniform": [
      {
        "k": 1,
        "buckets": 1,
        "padding_tokens": 467597.0,
        "recompile_ms": 800.0,
        "padding_ms": 9351.9,
        "total_ms": 10151.9
      },
      {
        "k": 2,
        "buckets": 2,
        "padding_tokens": 280924.0,
        "recompile_ms": 1600.0,
        "padding_ms": 5618.5,
        "total_ms": 7218.5
      },
      {
        "k": 3,
        "buckets": 3,
        "padding_tokens": 214263.0,
        "recompile_ms": 2400.0,
        "padding_ms": 4285.3,
        "total_ms": 6685.3
      },
      {
        "k": 4,
        "buckets": 4,
        "padding_tokens": 167434.0,
        "recompile_ms": 3200.0,
        "padding_ms": 3348.7,
        "total_ms": 6548.7
      },
      {
        "k": 5,
        "buckets": 5,
        "padding_tokens": 130843.0,
        "recompile_ms": 4000.0,
        "padding_ms": 2616.9,
        "total_ms": 6616.9
      },
      {
        "k": 6,
        "buckets": 6,
        "padding_tokens": 97572.0,
        "recompile_ms": 4800.0,
        "padding_ms": 1951.4,
        "total_ms": 6751.4
      },
      {
        "k": 7,
        "buckets": 7,
        "padding_tokens": 85667.0,
        "recompile_ms": 5600.0,
        "padding_ms": 1713.3,
        "total_ms": 7313.3
      },
      {
        "k": 8,
        "buckets": 8,
        "padding_tokens": 76876.0,
        "recompile_ms": 6400.0,
        "padding_ms": 1537.5,
        "total_ms": 7937.5
      },
      {
        "k": 9,
        "buckets": 9,
        "padding_tokens": 69065.0,
        "recompile_ms": 7200.0,
        "padding_ms": 1381.3,
        "total_ms": 8581.3
      },
      {
        "k": 10,
        "buckets": 10,
        "padding_tokens": 60831.0,
        "recompile_ms": 8000.0,
        "padding_ms": 1216.6,
        "total_ms": 9216.6
      },
      {
        "k": 11,
        "buckets": 11,
        "padding_tokens": 54544.0,
        "recompile_ms": 8800.0,
        "padding_ms": 1090.9,
        "total_ms": 9890.9
      },
      {
        "k": 12,
        "buckets": 12,
        "padding_tokens": 50330.0,
        "recompile_ms": 9600.0,
        "padding_ms": 1006.6,
        "total_ms": 10606.6
      },
      {
        "k": 13,
        "buckets": 13,
        "padding_tokens": 46404.0,
        "recompile_ms": 10400.0,
        "padding_ms": 928.1,
        "total_ms": 11328.1
      },
      {
        "k": 14,
        "buckets": 14,
        "padding_tokens": 42491.0,
        "recompile_ms": 11200.0,
        "padding_ms": 849.8,
        "total_ms": 12049.8
      },
      {
        "k": 15,
        "buckets": 15,
        "padding_tokens": 38973.0,
        "recompile_ms": 12000.0,
        "padding_ms": 779.5,
        "total_ms": 12779.5
      },
      {
        "k": 16,
        "buckets": 16,
        "padding_tokens": 37403.0,
        "recompile_ms": 12800.0,
        "padding_ms": 748.1,
        "total_ms": 13548.1
      }
    ]
  },
  "best": {
    "k": 3,
    "buckets": 3,
    "padding_tokens": 160081.0,
    "recompile_ms": 2400.0,
    "padding_ms": 3201.6,
    "total_ms": 5601.6,
    "boundaries": [
      181,
      275,
      325
    ]
  },
  "saving_vs_naive_pct": 44.8
};
