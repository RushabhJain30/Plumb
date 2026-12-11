"""The whole pipeline in one function: classify -> retrieve + suggest -> decide."""
from backend.classifier import classify
from backend.decision import decide
from backend.suggester import suggest


def triage(retriever, subject, body, provider=None):
    classification = classify(subject, body)
    suggestion = suggest(retriever, subject, body, provider)
    decision = decide(classification, suggestion)
    return {"subject": subject, "body": body, "classification": classification,
            "suggestion": suggestion, "decision": decision}