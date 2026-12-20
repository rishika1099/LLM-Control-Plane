#!/usr/bin/env python3
"""Summarise with provenance, validate the verifier, and report unsupported-sentence rate.

    python3 run_prov.py

Stages:
  1  validate the NLI verifier against claims with known supported/hallucinated labels
  2  summarise each passage, attribute every summary sentence to its best source span,
     verify entailment, and report the unsupported-sentence rate
"""
from __future__ import annotations

import json
import os
import time

import numpy as np

from prov.config import DASHBOARD, RESULTS
from prov.data import VALIDATION, passages
from prov.embed import Embedder, best_source
from prov.verify import Summariser, split_sentences


def main() -> None:
    began = time.time()
    docs = passages()
    summ = Summariser()
    embedder = Embedder()

    print("[1/2] validating the NLI verifier on known-labelled claims", flush=True)
    tp = tn = fp = fn = 0
    val_rows = []
    for key, claim, supported in VALIDATION:
        entailed, raw = summ.entails(docs[key], claim)
        val_rows.append({"passage": key, "claim": claim, "supported": supported, "verifier": entailed})
        if supported and entailed:
            tp += 1
        elif not supported and not entailed:
            tn += 1
        elif not supported and entailed:
            fp += 1
        else:
            fn += 1
    n = len(VALIDATION)
    accuracy = (tp + tn) / n
    # Hallucination detection = correctly flagging the unsupported claims.
    recall_halluc = tn / max(tn + fp, 1)
    precision_halluc = tn / max(tn + fn, 1)
    print(f"  verifier accuracy {accuracy:.2f}; hallucination recall {recall_halluc:.2f}, "
          f"precision {precision_halluc:.2f}", flush=True)

    print("[2/2] summarising with span attribution and entailment checks", flush=True)
    summaries = []
    total_sent = unsupported = 0
    for key, doc in docs.items():
        source_sents = split_sentences(doc)
        source_vecs = embedder.encode(source_sents)
        summary = summ.summarise(doc)
        summary_sents = split_sentences(summary)
        sum_vecs = embedder.encode(summary_sents)
        annotated = []
        for i, sent in enumerate(summary_sents):
            idx, sim = best_source(sum_vecs[i], source_vecs)
            span = source_sents[idx]
            entailed, _ = summ.entails(span, sent)
            annotated.append({"sentence": sent, "span": span, "similarity": round(sim, 3), "supported": entailed})
            total_sent += 1
            unsupported += int(not entailed)
        summaries.append({"passage": key, "document": doc, "sentences": annotated})
        flagged = sum(1 for a in annotated if not a["supported"])
        print(f"  {key}: {len(annotated)} sentences, {flagged} unsupported", flush=True)

    unsupported_rate = unsupported / max(total_sent, 1)
    print(f"  overall unsupported-sentence rate: {unsupported_rate:.2f}", flush=True)

    payload = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runtime_seconds": round(time.time() - began, 1),
        "verifier": {
            "n": n, "accuracy": round(accuracy, 4),
            "hallucination_recall": round(recall_halluc, 4),
            "hallucination_precision": round(precision_halluc, 4),
            "confusion": {"tp": tp, "tn": tn, "fp": fp, "fn": fn},
            "rows": val_rows,
        },
        "unsupported_rate": round(unsupported_rate, 4),
        "total_sentences": total_sent,
        "unsupported_sentences": unsupported,
        "summaries": summaries,
    }
    os.makedirs(RESULTS, exist_ok=True)
    os.makedirs(DASHBOARD, exist_ok=True)
    json.dump(payload, open(os.path.join(RESULTS, "prov.json"), "w"), indent=2)
    with open(os.path.join(DASHBOARD, "data.js"), "w") as handle:
        handle.write("window.PROV = ")
        json.dump(payload, handle, indent=2)
        handle.write(";\n")
    print(f"\ndone in {time.time() - began:.1f}s -> results/prov.json", flush=True)


if __name__ == "__main__":
    main()
