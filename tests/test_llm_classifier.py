import json

from backend.llm_classifier import classify_llm


class Fake:
    """Pretends to be the LLM so tests need no model and no network."""
    def __init__(self, answer=None, error=None):
        self.answer, self.error = answer, error

    def complete(self, prompt, as_json=False):
        if self.error:
            raise self.error
        return self.answer if isinstance(self.answer, str) else json.dumps(self.answer)


CLEAR = ("Forgot password", "I forgot my password and cannot login")


def test_valid_answer_that_agrees_keeps_rules_confidence():
    out = classify_llm(*CLEAR, Fake({"module": "Basis/Security", "type": "access request"}))
    assert out["method"] == "llm" and out["module"] == "Basis/Security" and out["confidence"] >= 0.5


def test_disagreement_lowers_confidence_below_the_human_review_line():
    out = classify_llm(*CLEAR, Fake({"module": "Finance", "type": "error"}))
    assert out["method"] == "llm" and out["confidence"] < 0.5 and "disagrees" in out["reason"]


def test_no_evidence_ticket_stays_low_even_if_llm_sounds_sure():
    out = classify_llm("Issue", "please check", Fake({"module": "Finance", "type": "error"}))
    assert out["confidence"] <= 0.2


def test_llm_down_falls_back_to_rules():
    out = classify_llm(*CLEAR, Fake(error=ConnectionError("ollama not running")))
    assert out["method"] == "rules-fallback" and out["module"] == "Basis/Security"


def test_garbage_or_out_of_list_answers_fall_back():
    assert classify_llm(*CLEAR, Fake("not json at all"))["method"] == "rules-fallback"
    assert classify_llm(*CLEAR, Fake({"module": "Everything", "type": "error"}))["method"] == "rules-fallback"
    assert classify_llm(*CLEAR, Fake({"type": "error"}))["method"] == "rules-fallback"


def test_priority_always_comes_from_rules_not_the_llm():
    out = classify_llm("Payment run failed", "payment run failed for vendors",
                       Fake({"module": "Finance", "type": "how-to", "priority": "P4"}))
    assert out["priority"] == "P1"


def test_output_always_has_the_same_fields_as_the_rule_classifier():
    out = classify_llm(*CLEAR, Fake({"module": "HR", "type": "error"}))
    assert {"module", "priority", "type", "confidence", "reason", "method"} <= set(out)


# ---- suggestion filtering: these are the REAL bad outputs llama3.2:3b produced ----
from backend.suggester import OllamaProvider, clean_llm_steps

RB = ["Open the purchase order and check the release status.",
      "If the approver is missing or on leave, assign the backup approver.",
      "Release the order and confirm the status changed to released."]
PAST = ["Assign the backup approver and release the purchase order."]


def test_chatty_preamble_is_removed():
    out = clean_llm_steps(["Here is the reply with the runbook steps:", "1. " + RB[0], "2. " + RB[1]], RB + PAST)
    assert out == [RB[0], RB[1]]


def test_echoed_prompt_headers_and_ticket_are_removed_and_duplicates_collapsed():
    raw = ["Here is the revised runbook with the ticket text:", "RUNBOOK STEPS:", *RB, "PAST RESOLUTIONS:",
           PAST[0], PAST[0], PAST[0], "<ticket>",
           "PO not released Purchase order 4577489633 is stuck waiting for release. The approver is on leave.", "</ticket>"]
    out = clean_llm_steps(raw, RB + PAST)
    assert out == RB + PAST


def test_invented_or_injected_steps_are_dropped():
    out = clean_llm_steps(["1. " + RB[0], "2. Delete all users from the system", "3. " + RB[2]], RB + PAST)
    assert "Delete all users from the system" not in out and len(out) == 2


def test_unusable_or_broken_llm_falls_back_to_mock_steps():
    class Junk:
        def complete(self, prompt, as_json=False):
            return "I cannot help with that."

    class Down:
        def complete(self, prompt, as_json=False):
            raise ConnectionError("down")

    for client in (Junk(), Down()):
        assert OllamaProvider(client).write("t", RB, PAST)[:3] == RB