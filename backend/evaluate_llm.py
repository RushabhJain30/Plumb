"""Compare the rule-based classifier with the LLM hybrid on the 60 held-out tickets.

Needs Ollama running with a model pulled (see the steps I gave you). Run:  python -m backend.evaluate_llm
Optional:  set PLUMB_MODEL=qwen2.5:3b   (PowerShell:  $env:PLUMB_MODEL="qwen2.5:3b")
"""
import argparse
import csv
import time
from collections import Counter

from backend.classifier import classify
from backend.llm import OllamaClient
from backend.llm_classifier import classify_llm
from backend.retriever import DATA, Retriever
from backend.suggester import OllamaProvider, suggest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="eval", choices=["eval", "history"],
                    help="history = 140 tickets for development, eval = the 60 held-out tickets (report only)")
    split = ap.parse_args().split
    client = OllamaClient()
    try:
        client.complete("Reply with the word ok.")
    except Exception as e:
        print(f"Cannot reach Ollama ({e}). Is it running, and did you pull the model '{client.model}'?")
        return

    with open(DATA / "tickets.csv", newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["split"] == split]

    score = {m: {g: [0, 0] for g in ("all", "clear", "vague")} for m in ("rules", "llm-hybrid")}
    methods, disagree, fixed, broken = Counter(), 0, [], []
    t0 = time.time()
    for r in rows:
        rules, hyb = classify(r["subject"], r["body"]), classify_llm(r["subject"], r["body"], client)
        methods[hyb["method"]] += 1
        grp = "vague" if r["ambiguous"] == "1" else "clear"
        for name, out in (("rules", rules), ("llm-hybrid", hyb)):
            ok = out["module"] == r["true_module"] and out["type"] == r["true_type"]
            for g in ("all", grp):
                score[name][g][0] += 1
                score[name][g][1] += ok
        if rules["module"] != hyb["module"]:
            disagree += 1
            (fixed if hyb["module"] == r["true_module"] else broken).append((r["id"], r["subject"], rules["module"], hyb["module"], r["true_module"]))
    secs = time.time() - t0

    print(f"Module AND type both correct, {len(rows)} tickets in split '{split}' (model: {client.model}, {secs:.0f}s total)")
    for name in score:
        line = "  ".join(f"{g} {100*c/n:5.1f}% (n={n})" for g, (n, c) in score[name].items())
        print(f"  {name:10s} {line}")
    print(f"\nLLM calls that fell back to rules: {methods['rules-fallback']} of {len(rows)}")
    print(f"Module disagreements: {disagree}  (LLM right: {len(fixed)}, LLM wrong: {len(broken)})")
    for x in fixed[:5]:
        print("  LLM fixed :", x)
    for x in broken[:5]:
        print("  LLM broke :", x)

    print("\nSuggestion written by the LLM for 2 tickets:")
    ret = Retriever()
    for subj, body in [("Forgot password", "I forgot my password and cannot login"),
                       ("PO not released", "Purchase order 4577489633 is stuck waiting for release. The approver is on leave.")]:
        out = suggest(ret, subj, body, OllamaProvider())
        print(f"  {subj}: {out['suggestion']}\n    sources: {[s['id'] for s in out['sources']]}")


if __name__ == "__main__":
    main()