"""Rule-based ticket classifier (Step 3a).

Reads a ticket and returns module, priority, type and a confidence score.
It is deliberately simple: keyword scores. Step 3b adds an LLM classifier,
and this one stays as the fallback and as the baseline to beat.
"""
import re

MODULES = ["Finance", "Materials Management", "Sales and Distribution", "HR", "Basis/Security"]
TYPES = ["error", "access request", "how-to", "data fix", "config change"]

# keyword -> weight. A strong, specific word counts more than a generic one.
MODULE_KEYWORDS = {
    "Finance": {"invoice": 3, "payment run": 4, "vendor": 2, "bank details": 3, "period end": 3,
                "month end": 3, "month-end": 3, "closing": 2, "close the month": 3, "ledger": 3,
                "amount differs": 2, "price difference": 2},
    "Materials Management": {"purchase order": 3, "po ": 2, "goods receipt": 3, "gr ": 2, "material": 2,
                             "mat-": 3, "approver": 2, "released": 1, "release": 1, "quantity": 1,
                             "received": 2, "stock": 1},
    "Sales and Distribution": {"sales order": 3, "delivery": 4, "credit": 3, "customer": 2, "pricing": 3,
                               "price for": 3, "condition": 2, "order for customer": 3},
    "HR": {"payroll": 4, "leave": 3, "salary": 2, "employee": 2, "balance": 2, "carry forward": 3},
    "Basis/Security": {"password": 4, "login": 3, "locked": 3, "unlock": 3, "role": 4, "access": 2,
                       "transport": 4, "batch job": 4, "nightly job": 4, "job cancelled": 4, "user ": 1},
}

TYPE_KEYWORDS = {
    "access request": {"need access": 3, "role": 2, "give me": 2, "password": 2, "forgot": 2, "access to": 2, "expired": 2},
    "how-to": {"steps": 3, "how to": 3, "share the steps": 3, "order of jobs": 3, "new in team": 2},
    "data fix": {"correct": 3, "should be": 3, "wrong quantity": 3, "did not carry": 3, "shows 2": 1, "but the system shows": 3},
    "config change": {"no price": 3, "pricing condition": 3, "condition not found": 3, "transport": 3, "not found": 1},
    "error": {"error": 2, "failed": 2, "fails": 2, "blocked": 2, "stuck": 2, "cannot": 1, "locked": 2, "cancelled": 2, "not getting": 2},
}


def _normalise(text):
    return " " + re.sub(r"\s+", " ", text.lower()) + " "


def _score(text, table):
    """Return {label: score} and the list of keywords that matched."""
    scores, hits = {}, []
    for label, words in table.items():
        total = 0
        for word, weight in words.items():
            if word in text:
                total += weight
                hits.append(word.strip())
        scores[label] = total
    return scores, hits


def _best(scores):
    """Pick the top label and a margin (top minus second) to judge how clear it was."""
    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    top, second = ranked[0], ranked[1]
    return top[0], top[1], top[1] - second[1]


def classify(subject, body):
    text = _normalise(subject + " " + body)
    m_scores, m_hits = _score(text, MODULE_KEYWORDS)
    t_scores, t_hits = _score(text, TYPE_KEYWORDS)

    module, m_top, m_margin = _best(m_scores)
    ttype, t_top, t_margin = _best(t_scores)

    # no evidence at all: still answer, but with very low confidence
    if m_top == 0:
        module = "Basis/Security"
    if t_top == 0:
        ttype = "error"

    # priority from simple rules
    if ("payment run" in text or "payroll" in text) and ttype == "error":
        priority = "P1"
    elif ttype == "how-to":
        priority = "P4"
    elif ttype in ("access request", "data fix", "config change"):
        priority = "P3"
    else:
        priority = "P2"

    # confidence: more matched evidence and a bigger gap between 1st and 2nd means more sure
    evidence = min(m_top, 6) / 6
    clarity = min(m_margin, 4) / 4
    confidence = round(0.2 + 0.5 * evidence + 0.3 * clarity, 2) if m_top > 0 else 0.1

    reason = "matched: " + (", ".join(sorted(set(m_hits + t_hits))) or "nothing")
    return {"module": module, "priority": priority, "type": ttype,
            "confidence": confidence, "reason": reason, "method": "rules"}