"""Measure retrieval on the held-out eval tickets. Run:  python -m backend.evaluate_retriever"""
import csv

from backend.retriever import Retriever, DATA


def main():
    with open(DATA / "tickets.csv", newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["split"] == "eval"]
    ret = Retriever()
    stats = {"all": [0, 0, 0], "clear": [0, 0, 0], "vague": [0, 0, 0]}  # n, runbook hits, via-ticket hits
    misses = []
    for r in rows:
        res = ret.search(r["subject"] + " " + r["body"])
        rb_hit = r["true_runbook"] in [x["key"] for x in res["runbooks"]]
        tk_hit = r["true_runbook"] in [t["runbook"] for t in res["tickets"]]
        for g in ("all", "vague" if r["ambiguous"] == "1" else "clear"):
            stats[g][0] += 1
            stats[g][1] += rb_hit
            stats[g][2] += tk_hit
        if not rb_hit and r["ambiguous"] == "0":
            misses.append((r["id"], r["subject"], r["true_runbook"], [x["key"] for x in res["runbooks"]]))
    print("Retrieval on the 60 held-out tickets (hit = the right runbook is in the results)")
    for g, (n, rb, tk) in stats.items():
        print(f"  {g:6s} n={n:2d}  runbook in top 2: {100*rb/n:5.1f}%   runbook via top-3 similar tickets: {100*tk/n:5.1f}%")
    print("\nClear tickets where the runbook search missed:")
    for m in misses[:8]:
        print("  ", m)


if __name__ == "__main__":
    main()