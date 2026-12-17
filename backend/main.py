import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from backend.actions import ActionStore, extract_params
from backend.erp import MockERP
from backend.llm import OllamaClient
from backend.retriever import DATA, Retriever
from backend.suggester import OllamaProvider
from backend.review_queue import ReviewQueue
from backend.triage import triage

app = FastAPI(title="Plumb")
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


@app.post("/triage")
def post_triage(ticket: TicketIn):
    result = triage(retriever, ticket.subject, ticket.body, provider, llm_client)
    if result["decision"]["action"] != "auto_suggest":
        result["queue_id"] = queue.add(result)
    return result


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
    """Triage the ticket and, only if it is safe, PROPOSE an ERP action. Nothing is executed."""
    result = triage(retriever, ticket.subject, ticket.body, provider, llm_client)
    out = {"decision": result["decision"], "sources": result["suggestion"]["sources"], "action": None}
    if result["decision"]["action"] != "auto_suggest":
        out["reason"] = "not auto_suggest: a human must handle this ticket"
        return out
    runbook = result["suggestion"]["sources"][0]["id"]
    action, params, why = extract_params(runbook, ticket.subject + " " + ticket.body)
    if action is None:
        out["reason"] = why
        return out
    out["action"] = {"id": actions.propose(ticket.subject, ticket.body, action, params),
                     "name": action, "params": params, "status": "proposed"}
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