"""Measure the decision engine on the 60 held-out tickets. Run:  python -m backend.evaluate_decision

Key question: of the tickets Plumb handles WITHOUT a human, how many are right?
"""
import csv
from collections import Counter

from backend.retriever import Retriever, DATA
from backend.triage import triage


def main():
    with open(DATA / "tickets.csv", newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["split"] == "eval"]
    ret = Retriever()
    actions = Counter()
    auto_total = auto_rb = auto_mod = 0
    vague_auto = 0
    wrong = []
    for r in rows:
        res = triage(ret, r["subject"], r["body"])
        act = res["decision"]["action"]
        actions[act] += 1
        if act == "auto_suggest":
            auto_total += 1
            top = res["suggestion"]["sources"][0]["id"]
            rb_ok = top == r["true_runbook"]
            mod_ok = res["classification"]["module"] == r["true_module"]
            auto_rb += rb_ok
            auto_mod += mod_ok
            vague_auto += r["ambiguous"] == "1"
            if not (rb_ok and mod_ok):
                wrong.append((r["id"], r["subject"], "runbook ok" if rb_ok else "RUNBOOK WRONG",
                              "module ok" if mod_ok else f"module {res['classification']['module']} (true {r['true_module']})"))
    n = len(rows)
    print(f"Decision engine on {n} held-out tickets")
    for a in ("auto_suggest", "human_review", "escalate"):
        print(f"  {a:13s} {actions[a]:3d}  ({100*actions[a]/n:.1f}%)")
    if auto_total:
        print(f"\nOf the {auto_total} auto-suggested tickets:")
        print(f"  correct runbook (the suggested fix): {auto_rb} ({100*auto_rb/auto_total:.1f}%)")
        print(f"  correct module label:                {auto_mod} ({100*auto_mod/auto_total:.1f}%)")
        print(f"Vague tickets that slipped through to auto_suggest: {vague_auto}")
    for w in wrong[:8]:
        print("  wrong:", w)


if __name__ == "__main__":
    main()