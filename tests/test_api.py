from fastapi.testclient import TestClient

from backend import main

client = TestClient(main.app)


def test_vague_ticket_lands_in_queue_and_can_be_corrected():
    main.queue = main.ReviewQueue()  # fresh in-memory queue for the test
    r = client.post("/triage", json={"subject": "Issue", "body": "please check"}).json()
    assert r["decision"]["action"] != "auto_suggest"
    qid = r["queue_id"]
    assert any(i["id"] == qid for i in client.get("/queue").json())
    ok = client.post(f"/queue/{qid}/review",
                     json={"decision": "correct", "corrected_runbook": "password_reset", "note": "pw reset"})
    assert ok.status_code == 200
    again = client.post(f"/queue/{qid}/review", json={"decision": "approve"})
    assert again.status_code == 409


def test_clear_ticket_is_not_queued():
    r = client.post("/triage", json={"subject": "Forgot password",
                                     "body": "I forgot my password and cannot login"}).json()
    assert r["decision"]["action"] == "auto_suggest"
    assert "queue_id" not in r