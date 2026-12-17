"""The whole pipeline in one function: classify -> retrieve + suggest -> decide."""
from backend.classifier import classify
from backend.decision import decide
from backend.llm_classifier import classify_llm
from backend.suggester import suggest


def triage(retriever, subject, body, provider=None, llm_client=None):
    """llm_client=None uses the rule-based classifier only. Pass a client to use the hybrid."""
    if llm_client is None:
        classification = classify(subject, body)
    else:
        classification = classify_llm(subject, body, llm_client)
    suggestion = suggest(retriever, subject, body, provider)
    decision = decide(classification, suggestion)
    return {"subject": subject, "body": body, "classification": classification,
            "suggestion": suggestion, "decision": decision}