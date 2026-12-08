from backend.retriever import Retriever


def test_finds_password_runbook():
    r = Retriever().search("forgot my password cannot login")
    assert r["runbooks"][0]["key"] in ("password_reset", "user_lock_unlock")
    assert len(r["tickets"]) == 3


def test_scores_are_between_0_and_1():
    r = Retriever().search("payment run failed bank details missing")
    assert all(0 <= x["score"] <= 1 for x in r["tickets"] + r["runbooks"])


def test_gibberish_has_low_support():
    r = Retriever().search("zzqx plmk")
    assert r["best_score"] < 0.2


def test_only_history_tickets_are_searchable():
    import csv
    from backend.retriever import DATA
    with open(DATA / "tickets.csv", newline="", encoding="utf-8") as f:
        eval_ids = {x["id"] for x in csv.DictReader(f) if x["split"] == "eval"}
    ids = {t["id"] for t in Retriever().tickets}
    assert not (ids & eval_ids)


def test_learning_adds_a_ticket():
    ret = Retriever()
    n = len(ret.tickets)
    ret.add_ticket("TX1", "badge reader broken door", "password_reset", "n/a")
    assert len(ret.tickets) == n + 1