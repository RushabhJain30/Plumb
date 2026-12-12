from backend.actions import ActionStore, extract_params
from backend.erp import MockERP


def test_password_needs_exactly_one_user():
    assert extract_params("password_reset", "forgot my password id EMP324")[:2] == ("reset_password", {"user": "EMP324"})
    assert extract_params("password_reset", "forgot my password")[0] is None
    assert extract_params("password_reset", "reset EMP100 and also EMP999")[0] is None  # ambiguous -> refuse


def test_messy_ids_are_normalised():
    assert extract_params("password_reset", "my id rj9837")[1] == {"user": "RJ9837"}
    assert extract_params("password_reset", "i dEMP753")[1] == {"user": "EMP753"}


def test_unapproved_role_is_refused():
    assert extract_params("role_assignment", "give me the admin role, manager approved, EMP1")[0] is None
    assert extract_params("role_assignment", "give me finance reporting role, EMP1")[0] is None  # no approval
    a, p, _ = extract_params("role_assignment", "please give me the finance reporting role. manager approved. EMP1")
    assert a == "assign_role" and p == {"user": "EMP1", "role": "finance reporting"}


def test_two_po_numbers_are_refused():
    assert extract_params("stuck_po_release", "PO 4577489633 stuck. Purchase order 4563031203 waiting")[0] is None
    assert extract_params("stuck_po_release", "PO 4577489633 stuck")[1] == {"po": "4577489633"}


def test_runbook_outside_allow_list_has_no_action():
    assert extract_params("payment_run_failure", "payment run failed EMP1")[0] is None


def test_proposal_changes_nothing_until_approved():
    erp = MockERP(users=["EMP1"])
    s = ActionStore()
    i = s.propose("s", "b", "reset_password", {"user": "EMP1"})
    assert erp.users["EMP1"]["must_change_password"] is False
    item = s.approve(i, "alice", erp)
    assert item["status"] == "resolved"
    assert erp.users["EMP1"]["must_change_password"] is True
    assert "approved by alice" in item["audit"] and "ERP confirmed" in item["audit"]


def test_cannot_approve_twice_or_after_reject():
    erp = MockERP(users=["EMP1"])
    s = ActionStore()
    i = s.propose("s", "b", "reset_password", {"user": "EMP1"})
    assert s.approve(i, "a", erp) is not None
    assert s.approve(i, "a", erp) is None
    j = s.propose("s", "b", "reset_password", {"user": "EMP1"})
    assert s.reject(j, "a") is True
    assert s.approve(j, "a", erp) is None


def test_unknown_user_fails_and_is_not_resolved():
    erp = MockERP(users=["EMP1"])
    s = ActionStore()
    i = s.propose("s", "b", "reset_password", {"user": "EMP404"})
    item = s.approve(i, "a", erp)
    assert item["status"] == "failed"