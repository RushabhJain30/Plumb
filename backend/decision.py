"""Decision engine (Step 6). Plain code, no AI.

Looks at what the classifier and suggester produced and picks ONE outcome:
  escalate      -> urgent (P1): a human must look at it now
  human_review  -> not confident or not enough evidence: a human checks it
  auto_suggest  -> confident and well supported: show the suggestion, still needs approval to act

Why plain code and not the LLM? Rules can be read, tested and explained. An LLM
deciding when to trust itself is the thing we do NOT want.
"""

MIN_CLASSIFIER_CONFIDENCE = 0.5
MIN_SUPPORT = 0.3


def decide(classification, suggestion):
    reasons = []

    if classification["priority"] == "P1":
        return {"action": "escalate", "reasons": ["priority is P1 (business critical)"]}

    if suggestion["suggestion"] is None:
        reasons.append("no suggestion: not enough similar evidence")
    if classification["confidence"] < MIN_CLASSIFIER_CONFIDENCE:
        reasons.append(f"classifier confidence {classification['confidence']} is below {MIN_CLASSIFIER_CONFIDENCE}")
    if suggestion["support"] < MIN_SUPPORT:
        reasons.append(f"retrieval support {suggestion['support']} is below {MIN_SUPPORT}")

    if reasons:
        return {"action": "human_review", "reasons": reasons}
    return {"action": "auto_suggest", "reasons": ["confident classification and well-supported suggestion"]}