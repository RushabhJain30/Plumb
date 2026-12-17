import os
from collections import Counter

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.actions import ActionStore, extract_params
from backend.erp import MockERP
from backend.llm import OllamaClient
from backend.retriever import DATA, Retriever
from backend.suggester import OllamaProvider
from backend.review_queue import ReviewQueue
from backend.triage import triage

app = FastAPI(title="Plumb")
# The dashboard (a different port) is allowed to call this API. Local development only.
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["*"], allow_headers=["*"])
metrics = Counter()   # how many tickets went each way since the server started
retriever = Retriever()
queue = ReviewQueue("plumb_queue.db")
erp = MockERP.seed_from_csv(DATA / "tickets.csv")
actions = ActionStore("plumb_actions.db")

# PLUMB_LLM=suggest -> local LLM writes the suggestion text (output is filtered). Classifier stays rules.
# PLUMB_LLM=full    -> LLM also proposes module/type. On our held-out test a 3B model was WORSE than the
#                      rules (see docs/results.md), so this is off by default.
LLM_MODE = os.environ.get("PLUMB_LLM", "")
provider = OllamaProvider() if LLM_MODE in ("suggest", "full", "ollama") else None
llm_client = OllamaClient() if LLM_MODE in ("full", "ollama") else None


class TicketIn(BaseModel):
    subject: str
    body: str


class ReviewIn(BaseModel):
    decision: str  # approve | reject | correct
    note: str = ""
    corrected_runbook: str | None = None


class ApprovalIn(BaseModel):
    approver: str


@app.get("/health")
def health():
    return {"status": "ok"}


def run_pipeline(subject, body):
    """classify -> suggest -> decide, count it, queue it if a human is needed, propose an ERP action if safe."""
    result = triage(retriever, subject, body, provider, llm_client)
    action = result["decision"]["action"]
    metrics["total"] += 1
    metrics[action] += 1
    if action != "auto_suggest":
        result["queue_id"] = queue.add(result)
        result["proposed_action"] = None
        result["action_note"] = "not auto_suggest: a human must handle this ticket"
        return result
    runbook = result["suggestion"]["sources"][0]["id"]
    name, params, why = extract_params(runbook, subject + " " + body)
    if name is None:
        result["proposed_action"], result["action_note"] = None, why
    else:
        result["proposed_action"] = {"id": actions.propose(subject, body, name, params),
                                     "name": name, "params": params, "status": "proposed"}
    return result


@app.post("/triage")
def post_triage(ticket: TicketIn):
    return run_pipeline(ticket.subject, ticket.body)


@app.get("/queue")
def get_queue():
    return queue.pending()


@app.post("/queue/{item_id}/review")
def review(item_id: int, body: ReviewIn):
    item = queue.get(item_id)
    if item is None:
        raise HTTPException(404, "no such queue item")
    try:
        ok = queue.review(item_id, body.decision, body.note, body.corrected_runbook)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if not ok:
        raise HTTPException(409, "already reviewed")
    if body.decision == "correct":
        retriever.add_ticket(f"Q{item_id}", item["subject"] + " " + item["body"], body.corrected_runbook, body.note)
    return {"id": item_id, "status": "done"}


@app.post("/actions/propose")
def propose_action(ticket: TicketIn):
    """Same pipeline as /triage, returned in a compact form. Nothing is executed."""
    r = run_pipeline(ticket.subject, ticket.body)
    out = {"decision": r["decision"], "sources": r["suggestion"]["sources"], "action": r["proposed_action"]}
    if r["proposed_action"] is None:
        out["reason"] = r["action_note"]
    return out


@app.get("/actions")
def list_actions():
    return actions.list()


@app.post("/actions/{item_id}/approve")
def approve_action(item_id: int, body: ApprovalIn):
    if actions.get(item_id) is None:
        raise HTTPException(404, "no such action")
    item = actions.approve(item_id, body.approver, erp)
    if item is None:
        raise HTTPException(409, "action is not waiting for approval")
    return item


@app.post("/actions/{item_id}/reject")
def reject_action(item_id: int, body: ApprovalIn):
    if actions.get(item_id) is None:
        raise HTTPException(404, "no such action")
    if not actions.reject(item_id, body.approver):
        raise HTTPException(409, "action is not waiting for approval")
    return {"id": item_id, "status": "rejected"}


@app.get("/erp/state")
def erp_state():
    """Demo only: see what the mock ERP looks like."""
    return {"users": {u: {**v, "roles": sorted(v["roles"])} for u, v in erp.users.items() if
                      v["must_change_password"] or v["roles"] or v["locked"]},
            "purchase_orders_released": [p for p, v in erp.pos.items() if v["status"] == "released"]}


@app.get("/runbooks")
def list_runbooks():
    return sorted(r["key"] for r in retriever.runbooks)


@app.get("/metrics")
def get_metrics():
    total = metrics["total"]
    pct = lambda n: round(100 * n / total, 1) if total else 0.0
    by_status = Counter(a["status"] for a in actions.list())
    return {"total": total,
            "auto_suggest": metrics["auto_suggest"], "human_review": metrics["human_review"],
            "escalate": metrics["escalate"],
            "auto_suggest_pct": pct(metrics["auto_suggest"]), "human_review_pct": pct(metrics["human_review"]),
            "escalate_pct": pct(metrics["escalate"]),
            "queue_pending": len(queue.pending()),
            "actions": {k: by_status[k] for k in ("proposed", "resolved", "failed", "rejected")}}