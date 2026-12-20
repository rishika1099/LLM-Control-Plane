"""The baseline any language-model router has to beat, on the same test set and the same metrics.

    python3 scripts/baseline.py      reads data/clinc/*.parquet, writes data/clinc/labels.json
                                     and evals/baseline.json

Data: CLINC150 "plus" (Larson et al., 2019): 150 intents across banking, travel, work, small talk
and more, plus out-of-scope queries that belong to none of them. The queries were written by
crowd workers, not taken from a live product, and the evaluation says so.

The metrics a customer cares about, not just accuracy:
    in-scope accuracy     of queries that have an intent, the share routed to the right one
    out-of-scope recall   of queries that have none, the share the router declines
    false accept rate     of queries that have none, the share it confidently routes somewhere:
                          the bot answering a question it should have handed to a person

Two ways to handle out-of-scope, both measured:
    as a class            train on the out-of-scope examples like any other intent
    as a threshold        train on intents only; decline when the top probability is below a
                          threshold chosen on the validation split, never on test
"""

import json
import re
import urllib.request

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_union

README = "https://huggingface.co/datasets/clinc/clinc_oos/resolve/main/README.md"


def label_names() -> list[str]:
    text = urllib.request.urlopen(README, timeout=60).read().decode()
    seg = text[text.index("config_name: plus"):]
    names = dict(re.findall(r"'(\d+)': (\S+)", seg[:12000]))
    return [names[str(i)] for i in range(len(names))]


def score(y_true: np.ndarray, y_pred: np.ndarray, oos: int) -> dict:
    ins, out = y_true != oos, y_true == oos
    return {
        "in_scope_accuracy": float((y_pred[ins] == y_true[ins]).mean()),
        "out_of_scope_recall": float((y_pred[out] == oos).mean()),
        "false_accept_rate": float((y_pred[out] != oos).mean()),
        "wrongly_declined_in_scope": float((y_pred[ins] == oos).mean()),
        "overall_accuracy": float((y_pred == y_true).mean()),
    }


def main():
    names = label_names()
    json.dump(names, open("data/clinc/labels.json", "w"), indent=0)
    oos = names.index("oos")
    train, val, test = (pd.read_parquet(f"data/clinc/{s}.parquet") for s in ("train", "validation", "test"))
    print(f"{len(names)} labels; out-of-scope is {oos}; train {len(train)}, val {len(val)}, test {len(test)}; "
          f"out-of-scope share of test {(test.intent == oos).mean():.3f}")

    features = make_union(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1),
                          TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True, min_df=2))
    xtr = features.fit_transform(train.text)
    xva, xte = features.transform(val.text), features.transform(test.text)
    results = {}

    # 1. Out-of-scope as a class.
    clf = LogisticRegression(C=10, max_iter=3000).fit(xtr, train.intent)
    results["tf-idf, out-of-scope as a class"] = score(test.intent.values, clf.predict(xte), oos)

    # 2. Intents only, with a confidence threshold chosen on validation.
    ins = train.intent != oos
    clf2 = LogisticRegression(C=10, max_iter=3000).fit(xtr[ins.values], train.intent[ins])
    classes = clf2.classes_

    def predict(x, t):
        p = clf2.predict_proba(x)
        return np.where(p.max(axis=1) >= t, classes[p.argmax(axis=1)], oos)

    grid = np.linspace(0.05, 0.9, 35)
    best = max(grid, key=lambda t: score(val.intent.values, predict(xva, t), oos)["overall_accuracy"])
    results["tf-idf, intents only + threshold"] = {**score(test.intent.values, predict(xte, best), oos),
                                                   "threshold_from_validation": float(best)}

    # The trade-off curve on test, for the report: every threshold, not just the chosen one.
    curve = [{"threshold": float(t), **score(test.intent.values, predict(xte, t), oos)} for t in grid]

    for k, v in results.items():
        print(f"{k:36} in-scope acc {v['in_scope_accuracy']:.3f}  oos recall {v['out_of_scope_recall']:.3f}  "
              f"false accept {v['false_accept_rate']:.3f}  overall {v['overall_accuracy']:.3f}")
    json.dump({"labels": len(names), "test_size": int(len(test)), "results": results, "threshold_curve": curve},
              open("evals/baseline.json", "w"), indent=2)


if __name__ == "__main__":
    main()
