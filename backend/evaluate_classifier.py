"""Measure the classifier on the tickets. Run:  python -m backend.evaluate_classifier"""
import csv
from collections import Counter, defaultdict
from pathlib import Path

from backend.classifier import classify

CSV = Path(__file__).resolve().parent.parent / "data" / "tickets.csv"


def load(split):
    with open(CSV, newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["split"] == split]


def evaluate(rows):
    ok = Counter()
    wrong = []
    for r in rows:
        p = classify(r["subject"], r["body"])
        for field, truth in (("module", "true_module"), ("priority", "true_priority"), ("type", "true_type")):
            if p[field] == r[truth]:
                ok[field] += 1
            elif field == "module":
                wrong.append((r["id"], r["subject"], r["true_module"], p["module"], p["confidence"]))
    n = len(rows)
    return {k: round(100 * ok[k] / n, 1) for k in ("module", "priority", "type")}, wrong


if __name__ == "__main__":
    for split in ("history", "eval"):
        rows = load(split)
        clear = [r for r in rows if r["ambiguous"] == "0"]
        vague = [r for r in rows if r["ambiguous"] == "1"]
        total, wrong = evaluate(rows)
        print(f"\n== {split} ({len(rows)} tickets) accuracy %: {total}")
        print("   clear tickets  :", evaluate(clear)[0], f"({len(clear)})")
        print("   vague tickets  :", evaluate(vague)[0], f"({len(vague)})")
        if split == "eval":
            print("\nSome module mistakes (id, subject, true, predicted, confidence):")
            for w in wrong[:8]:
                print("  ", w)