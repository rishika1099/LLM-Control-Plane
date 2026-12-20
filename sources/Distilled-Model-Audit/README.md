# Distillation Receipts

**"16.9x smaller, 1.4 points below the teacher" is true, and it is the smallest number on the
receipt.**

Distillation is reported as a single line. That line says nothing about which inputs the student
gave up, whether it is still the same function as the teacher, or whether the confidence it
reports still means anything.

This trains a real teacher and real students on real MNIST and issues a receipt.

```bash
pip install torch scikit-learn numpy
python3 run_receipt.py
open dashboard/index.html
```

About 25 seconds. First run downloads MNIST from OpenML and caches it.

## The receipt

Teacher: 932k parameters, 97.2% accurate. Student: 55k parameters, distilled, 3 seeds.

| line item | teacher | student | |
|---|---|---|---|
| overall accuracy | 97.2% | 95.8% | the headline: 1.4 points |
| accuracy on digit 9 (worst class) | 96.6% | 93.8% | **2.8 points, 2.0x the headline** |
| agreement with the teacher | 100% | 97.0% | a different function on 1 input in 33 |
| agreement where the teacher was right | 100% | 98.5% | |
| agreement where the teacher was wrong | 100% | **61.9%** | it did not inherit the mistakes |
| calibration error | 0.0211 | 0.0309 | **1.5x worse** |

**The loss is concentrated where the teacher was already struggling.** Split by the teacher's own
confidence:

| band | inputs | teacher | student |
|---|---|---|---|
| below 0.9 | 69 | 55.1% | 49.3% |
| 0.9 to 0.99 | 80 | 71.2% | 52.9% |
| above 0.99 | 2851 | 98.9% | 98.2% |

95% of the test set is easy, so 95% of the headline is a measurement of the easy part. On the
middle band the student is **18 points** behind, not 1.4.

## Did distillation buy anything?

Every distilled student is matched against a same-size student trained from scratch on the same
data. This is the comparison most distillation results omit.

| compression | distilled | from scratch |
|---|---|---|
| 71.7x | 92.69% | 93.00% |
| 35.2x | 94.64% | 94.54% |
| 16.9x | 95.82% | 95.90% |
| 7.9x | 96.58% | 96.43% |

Averaged over four sizes, distilling is worth **-0.03 points** of accuracy and **-0.02 points**
of agreement with the teacher. Both are indistinguishable from zero at 3 seeds.

On this task, at these sizes, the teacher's soft targets bought nothing the labels did not
already provide, not even the thing distillation is supposed to be best at, which is making the
student behave like the teacher rather than merely score like it.

**The compression was real. The distillation was not doing the work.**

## Caveats

MNIST with an MLP teacher is a friendly, saturated task, and the null result on distillation
should not be read as a general one. Distillation's reported benefits are largest where the
teacher's dark knowledge is richest, which is not a 97%-accurate 10-class digit classifier. The
receipt methodology is the transferable part; the null is a property of this setup.

Three seeds is enough to say the distillation gain is not large. It is not enough to say it is
exactly zero.

`agreement where the teacher was wrong` reads as a good number here because the teacher's errors
are mostly genuinely ambiguous digits. On a task where the teacher has systematic biases, the
same line would be the one that tells you whether you inherited them.

## Layout

```
run_receipt.py       teacher, students, from-scratch controls, and the audit
receipt/train.py     models and the distillation loss
receipt/data.py      real MNIST via OpenML, cached
results/receipt.json every line item for every student
dashboard/           self-contained dashboard, no CDN
```
