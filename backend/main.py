from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from backend.retriever import Retriever
from backend.review_queue import ReviewQueue
from backend.triage import triage

app = FastAPI(title="Plumb")
retriever = Retriever()
queue = ReviewQueue("plumb_queue.db")


class TicketIn(BaseModel):
    subject: str
    body: str


class ReviewIn(BaseModel):
    decision: str  # approve | reject | correct
    note: str = ""
    corrected_runbook: str | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/triage")
def post_triage(ticket: TicketIn):
    result = triage(retriever, ticket.subject, ticket.body)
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