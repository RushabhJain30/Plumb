from backend.classifier import classify, MODULES, TYPES


def test_password_ticket():
    r = classify("Cannot login, forgot password", "Hi, I forgot my password and cannot login. User id RJ1234.")
    assert r["module"] == "Basis/Security"
    assert r["type"] == "access request"
    assert r["priority"] == "P3"


def test_payment_run_is_p1():
    r = classify("Payment run failed", "Today's vendor payment run failed for 12 items")
    assert r["module"] == "Finance"
    assert r["priority"] == "P1"


def test_vague_ticket_has_low_confidence():
    r = classify("Not working", "it is not working again, please check urgently")
    assert r["confidence"] <= 0.3


def test_output_is_always_valid():
    r = classify("", "")
    assert r["module"] in MODULES and r["type"] in TYPES
    assert 0 <= r["confidence"] <= 1