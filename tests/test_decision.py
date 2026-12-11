from backend.decision import decide
from backend.review_queue import ReviewQueue

GOOD_SUG = {"suggestion": ["a"], "support": 0.6}
GOOD_CLS = {"priority": "P3", "confidence": 0.8}


def test_confident_and_supported_is_auto_suggest():
    assert decide(GOOD_CLS, GOOD_SUG)["action"] == "auto_suggest"


def test_p1_always_escalates_even_if_confident():
    assert decide({"priority": "P1", "confidence": 0.99}, GOOD_SUG)["action"] == "escalate"


def test_low_confidence_goes_to_human():
    out = decide({"priority": "P3", "confidence": 0.1}, GOOD_SUG)
    assert out["action"] == "human_review" and out["reasons"]


def test_no_suggestion_goes_to_human():
    out = decide(GOOD_CLS, {"suggestion": None, "support": 0.0})
    assert out["action"] == "human_review"


def test_queue_review_flow():
    q = ReviewQueue()
    i = q.add({"subject": "s", "body": "b"})
    assert len(q.pending()) == 1
    assert q.review(i, "approve") is True
    assert q.pending() == []
    assert q.review(i, "reject") is False  # cannot review twice


def test_correction_needs_a_runbook():
    q = ReviewQueue()
    i = q.add({"subject": "s", "body": "b"})
    try:
        q.review(i, "correct")
        assert False
    except ValueError:
        pass