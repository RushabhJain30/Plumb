"""Measure the approval-gated actions on the 60 held-out tickets. Run:  python -m backend.evaluate_actions

For every eval ticket: propose an action, approve every proposal (as an obedient human would),
then check the mock ERP really changed. Also counts why proposals were refused.
"""
import csv
from collections import Counter

from backend.actions import ActionStore, extract_params
from backend.erp import MockERP
from backend.retriever import DATA, Retriever
from backend.triage import triage


def main():
    with open(DATA / "tickets.csv", newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["split"] == "eval"]
    ret, erp, store = Retriever(), MockERP.seed_from_csv(DATA / "tickets.csv"), ActionStore()
    refused, proposed, wrong_action = Counter(), [], 0
    for r in rows:
        res = triage(ret, r["subject"], r["body"])
        if res["decision"]["action"] != "auto_suggest":
            refused["not auto_suggest (human handles it)"] += 1
            continue
        runbook = res["suggestion"]["sources"][0]["id"]
        action, params, why = extract_params(runbook, r["subject"] + " " + r["body"])
        if action is None:
            refused[why.split(" (")[0]] += 1
            continue
        if runbook != r["true_runbook"]:
            wrong_action += 1
        proposed.append(store.propose(r["subject"], r["body"], action, params))
    results = Counter(store.approve(i, "eval", erp)["status"] for i in proposed)
    n = len(rows)
    print(f"Actions on {n} held-out tickets")
    print(f"  proposed an ERP action: {len(proposed)}")
    for why, c in refused.most_common():
        print(f"  no action - {why}: {c}")
    print(f"\nOf {len(proposed)} approved proposals: resolved (ERP confirmed) {results['resolved']}, failed {results['failed']}")
    print(f"Proposals from the wrong runbook: {wrong_action}")


if __name__ == "__main__":
    main()