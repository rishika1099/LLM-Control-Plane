window.RCPT = {
  "generated": "2026-08-29T05:31:41Z",
  "runtime_seconds": 25.5,
  "dataset": "MNIST (OpenML)",
  "n_train": 12000,
  "n_test": 3000,
  "seeds": [
    0,
    1,
    2
  ],
  "teacher": {
    "width": 512,
    "depth": 3,
    "params": 932362,
    "accuracy": 0.972,
    "agreement": 1.0,
    "agreement_where_teacher_right": 1.0,
    "agreement_where_teacher_wrong": 1.0,
    "per_class": {
      "0": 0.9831460674157303,
      "1": 0.9813084112149533,
      "2": 0.9692307692307692,
      "3": 0.9558359621451105,
      "4": 0.9577464788732394,
      "5": 0.9514925373134329,
      "6": 0.9794520547945206,
      "7": 0.9815950920245399,
      "8": 0.9783393501805054,
      "9": 0.9765886287625418
    },
    "by_confidence": {
      "teacher below 0.9": 0.5507246376811594,
      "teacher 0.9 to 0.99": 0.7125,
      "teacher above 0.99": 0.9894773763591722
    },
    "band_sizes": {
      "teacher below 0.9": 69,
      "teacher 0.9 to 0.99": 80,
      "teacher above 0.99": 2851
    },
    "ece": 0.02107059897979101,
    "mean_confidence": 0.9924464225769043
  },
  "rows": [
    {
      "width": 16,
      "params": 13002,
      "compression": 71.7,
      "arms": {
        "distilled": {
          "accuracy": 0.9269,
          "accuracy_sd": 0.005,
          "agreement": 0.9369,
          "agreement_sd": 0.0051,
          "agreement_where_teacher_right": 0.9479,
          "agreement_where_teacher_right_sd": 0.0047,
          "agreement_where_teacher_wrong": 0.5556,
          "agreement_where_teacher_wrong_sd": 0.0202,
          "per_class": {
            "0": 0.9663,
            "1": 0.972,
            "2": 0.8923,
            "3": 0.8812,
            "4": 0.9272,
            "5": 0.8993,
            "6": 0.9635,
            "7": 0.9489,
            "8": 0.8857,
            "9": 0.913
          },
          "by_confidence": {
            "teacher below 0.9": 0.4106,
            "teacher 0.9 to 0.99": 0.4375,
            "teacher above 0.99": 0.9531
          },
          "band_sizes": {
            "teacher below 0.9": 69,
            "teacher 0.9 to 0.99": 80,
            "teacher above 0.99": 2851
          },
          "ece": 0.0523,
          "ece_sd": 0.0037,
          "mean_confidence": 0.979,
          "mean_confidence_sd": 0.0014
        },
        "from scratch": {
          "accuracy": 0.93,
          "accuracy_sd": 0.0031,
          "agreement": 0.94,
          "agreement_sd": 0.004,
          "agreement_where_teacher_right": 0.9515,
          "agreement_where_teacher_right_sd": 0.0037,
          "agreement_where_teacher_wrong": 0.5397,
          "agreement_where_teacher_wrong_sd": 0.0148,
          "per_class": {
            "0": 0.9625,
            "1": 0.9699,
            "2": 0.909,
            "3": 0.8833,
            "4": 0.919,
            "5": 0.8955,
            "6": 0.9612,
            "7": 0.9448,
            "8": 0.9097,
            "9": 0.9298
          },
          "by_confidence": {
            "teacher below 0.9": 0.4058,
            "teacher 0.9 to 0.99": 0.4917,
            "teacher above 0.99": 0.955
          },
          "band_sizes": {
            "teacher below 0.9": 69,
            "teacher 0.9 to 0.99": 80,
            "teacher above 0.99": 2851
          },
          "ece": 0.0129,
          "ece_sd": 0.0007,
          "mean_confidence": 0.9403,
          "mean_confidence_sd": 0.0032
        }
      },
      "accuracy_gap_to_teacher": 0.0451,
      "worst_class_gap": 0.0926,
      "worst_class": 8,
      "agreement_gain_from_distilling": -0.0031,
      "accuracy_gain_from_distilling": -0.0031
    },
    {
      "width": 32,
      "params": 26506,
      "compression": 35.2,
      "arms": {
        "distilled": {
          "accuracy": 0.9464,
          "accuracy_sd": 0.0026,
          "agreement": 0.9577,
          "agreement_sd": 0.0024,
          "agreement_where_teacher_right": 0.968,
          "agreement_where_teacher_right_sd": 0.0023,
          "agreement_where_teacher_wrong": 0.5992,
          "agreement_where_teacher_wrong_sd": 0.0112,
          "per_class": {
            "0": 0.9747,
            "1": 0.972,
            "2": 0.9269,
            "3": 0.9148,
            "4": 0.9448,
            "5": 0.9204,
            "6": 0.976,
            "7": 0.9601,
            "8": 0.923,
            "9": 0.9387
          },
          "by_confidence": {
            "teacher below 0.9": 0.4638,
            "teacher 0.9 to 0.99": 0.45,
            "teacher above 0.99": 0.9721
          },
          "band_sizes": {
            "teacher below 0.9": 69,
            "teacher 0.9 to 0.99": 80,
            "teacher above 0.99": 2851
          },
          "ece": 0.0386,
          "ece_sd": 0.0018,
          "mean_confidence": 0.9842,
          "mean_confidence_sd": 0.0006
        },
        "from scratch": {
          "accuracy": 0.9454,
          "accuracy_sd": 0.0008,
          "agreement": 0.9582,
          "agreement_sd": 0.0018,
          "agreement_where_teacher_right": 0.9679,
          "agreement_where_teacher_right_sd": 0.0006,
          "agreement_where_teacher_wrong": 0.623,
          "agreement_where_teacher_wrong_sd": 0.0499,
          "per_class": {
            "0": 0.9644,
            "1": 0.973,
            "2": 0.9256,
            "3": 0.9148,
            "4": 0.9343,
            "5": 0.9204,
            "6": 0.968,
            "7": 0.9714,
            "8": 0.929,
            "9": 0.9409
          },
          "by_confidence": {
            "teacher below 0.9": 0.4541,
            "teacher 0.9 to 0.99": 0.4708,
            "teacher above 0.99": 0.9707
          },
          "band_sizes": {
            "teacher below 0.9": 69,
            "teacher 0.9 to 0.99": 80,
            "teacher above 0.99": 2851
          },
          "ece": 0.017,
          "ece_sd": 0.003,
          "mean_confidence": 0.9598,
          "mean_confidence_sd": 0.0028
        }
      },
      "accuracy_gap_to_teacher": 0.0256,
      "worst_class_gap": 0.0553,
      "worst_class": 8,
      "agreement_gain_from_distilling": -0.0005,
      "accuracy_gain_from_distilling": 0.001
    },
    {
      "width": 64,
      "params": 55050,
      "compression": 16.9,
      "arms": {
        "distilled": {
          "accuracy": 0.9582,
          "accuracy_sd": 0.0006,
          "agreement": 0.9699,
          "agreement_sd": 0.0004,
          "agreement_where_teacher_right": 0.98,
          "agreement_where_teacher_right_sd": 0.0004,
          "agreement_where_teacher_wrong": 0.619,
          "agreement_where_teacher_wrong_sd": 0.0097,
          "per_class": {
            "0": 0.9775,
            "1": 0.9761,
            "2": 0.9513,
            "3": 0.9285,
            "4": 0.9437,
            "5": 0.9378,
            "6": 0.9715,
            "7": 0.9775,
            "8": 0.9615,
            "9": 0.9487
          },
          "by_confidence": {
            "teacher below 0.9": 0.4928,
            "teacher 0.9 to 0.99": 0.5292,
            "teacher above 0.99": 0.9815
          },
          "band_sizes": {
            "teacher below 0.9": 69,
            "teacher 0.9 to 0.99": 80,
            "teacher above 0.99": 2851
          },
          "ece": 0.0309,
          "ece_sd": 0.0009,
          "mean_confidence": 0.9879,
          "mean_confidence_sd": 0.0004
        },
        "from scratch": {
          "accuracy": 0.959,
          "accuracy_sd": 0.0014,
          "agreement": 0.9718,
          "agreement_sd": 0.0032,
          "agreement_where_teacher_right": 0.9811,
          "agreement_where_teacher_right_sd": 0.0024,
          "agreement_where_teacher_wrong": 0.6468,
          "agreement_where_teacher_wrong_sd": 0.0281,
          "per_class": {
            "0": 0.9728,
            "1": 0.9782,
            "2": 0.9564,
            "3": 0.9401,
            "4": 0.9554,
            "5": 0.9254,
            "6": 0.9783,
            "7": 0.9755,
            "8": 0.9615,
            "9": 0.9387
          },
          "by_confidence": {
            "teacher below 0.9": 0.4783,
            "teacher 0.9 to 0.99": 0.575,
            "teacher above 0.99": 0.9814
          },
          "band_sizes": {
            "teacher below 0.9": 69,
            "teacher 0.9 to 0.99": 80,
            "teacher above 0.99": 2851
          },
          "ece": 0.0203,
          "ece_sd": 0.0021,
          "mean_confidence": 0.9764,
          "mean_confidence_sd": 0.0003
        }
      },
      "accuracy_gap_to_teacher": 0.0138,
      "worst_class_gap": 0.0279,
      "worst_class": 9,
      "agreement_gain_from_distilling": -0.0019,
      "accuracy_gain_from_distilling": -0.0008
    },
    {
      "width": 128,
      "params": 118282,
      "compression": 7.9,
      "arms": {
        "distilled": {
          "accuracy": 0.9658,
          "accuracy_sd": 0.0006,
          "agreement": 0.9802,
          "agreement_sd": 0.0011,
          "agreement_where_teacher_right": 0.9889,
          "agreement_where_teacher_right_sd": 0.0008,
          "agreement_where_teacher_wrong": 0.6786,
          "agreement_where_teacher_wrong_sd": 0.0168,
          "per_class": {
            "0": 0.9766,
            "1": 0.9782,
            "2": 0.9551,
            "3": 0.9464,
            "4": 0.9566,
            "5": 0.9453,
            "6": 0.9795,
            "7": 0.9806,
            "8": 0.9795,
            "9": 0.9543
          },
          "by_confidence": {
            "teacher below 0.9": 0.4879,
            "teacher 0.9 to 0.99": 0.5958,
            "teacher above 0.99": 0.9877
          },
          "band_sizes": {
            "teacher below 0.9": 69,
            "teacher 0.9 to 0.99": 80,
            "teacher above 0.99": 2851
          },
          "ece": 0.0245,
          "ece_sd": 0.0004,
          "mean_confidence": 0.9902,
          "mean_confidence_sd": 0.0006
        },
        "from scratch": {
          "accuracy": 0.9643,
          "accuracy_sd": 0.0019,
          "agreement": 0.9756,
          "agreement_sd": 0.0018,
          "agreement_where_teacher_right": 0.9862,
          "agreement_where_teacher_right_sd": 0.0018,
          "agreement_where_teacher_wrong": 0.6071,
          "agreement_where_teacher_wrong_sd": 0.0257,
          "per_class": {
            "0": 0.9766,
            "1": 0.9782,
            "2": 0.95,
            "3": 0.9443,
            "4": 0.9613,
            "5": 0.9403,
            "6": 0.9817,
            "7": 0.9826,
            "8": 0.9687,
            "9": 0.9521
          },
          "by_confidence": {
            "teacher below 0.9": 0.5217,
            "teacher 0.9 to 0.99": 0.6333,
            "teacher above 0.99": 0.9843
          },
          "band_sizes": {
            "teacher below 0.9": 69,
            "teacher 0.9 to 0.99": 80,
            "teacher above 0.99": 2851
          },
          "ece": 0.021,
          "ece_sd": 0.0019,
          "mean_confidence": 0.9836,
          "mean_confidence_sd": 0.0008
        }
      },
      "accuracy_gap_to_teacher": 0.0062,
      "worst_class_gap": 0.0223,
      "worst_class": 9,
      "agreement_gain_from_distilling": 0.0046,
      "accuracy_gain_from_distilling": 0.0015
    }
  ],
  "headline": {
    "width": 64,
    "params": 55050,
    "compression": 16.9,
    "arms": {
      "distilled": {
        "accuracy": 0.9582,
        "accuracy_sd": 0.0006,
        "agreement": 0.9699,
        "agreement_sd": 0.0004,
        "agreement_where_teacher_right": 0.98,
        "agreement_where_teacher_right_sd": 0.0004,
        "agreement_where_teacher_wrong": 0.619,
        "agreement_where_teacher_wrong_sd": 0.0097,
        "per_class": {
          "0": 0.9775,
          "1": 0.9761,
          "2": 0.9513,
          "3": 0.9285,
          "4": 0.9437,
          "5": 0.9378,
          "6": 0.9715,
          "7": 0.9775,
          "8": 0.9615,
          "9": 0.9487
        },
        "by_confidence": {
          "teacher below 0.9": 0.4928,
          "teacher 0.9 to 0.99": 0.5292,
          "teacher above 0.99": 0.9815
        },
        "band_sizes": {
          "teacher below 0.9": 69,
          "teacher 0.9 to 0.99": 80,
          "teacher above 0.99": 2851
        },
        "ece": 0.0309,
        "ece_sd": 0.0009,
        "mean_confidence": 0.9879,
        "mean_confidence_sd": 0.0004
      },
      "from scratch": {
        "accuracy": 0.959,
        "accuracy_sd": 0.0014,
        "agreement": 0.9718,
        "agreement_sd": 0.0032,
        "agreement_where_teacher_right": 0.9811,
        "agreement_where_teacher_right_sd": 0.0024,
        "agreement_where_teacher_wrong": 0.6468,
        "agreement_where_teacher_wrong_sd": 0.0281,
        "per_class": {
          "0": 0.9728,
          "1": 0.9782,
          "2": 0.9564,
          "3": 0.9401,
          "4": 0.9554,
          "5": 0.9254,
          "6": 0.9783,
          "7": 0.9755,
          "8": 0.9615,
          "9": 0.9387
        },
        "by_confidence": {
          "teacher below 0.9": 0.4783,
          "teacher 0.9 to 0.99": 0.575,
          "teacher above 0.99": 0.9814
        },
        "band_sizes": {
          "teacher below 0.9": 69,
          "teacher 0.9 to 0.99": 80,
          "teacher above 0.99": 2851
        },
        "ece": 0.0203,
        "ece_sd": 0.0021,
        "mean_confidence": 0.9764,
        "mean_confidence_sd": 0.0003
      }
    },
    "accuracy_gap_to_teacher": 0.0138,
    "worst_class_gap": 0.0279,
    "worst_class": 9,
    "agreement_gain_from_distilling": -0.0019,
    "accuracy_gain_from_distilling": -0.0008
  },
  "distillation_accuracy_gain_mean": -0.0003,
  "distillation_agreement_gain_mean": -0.0002
};
