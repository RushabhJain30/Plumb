"""Human review queue (Step 6), stored in SQLite (a file database, built into Python, free).

A ticket that needs a human goes in as 'pending'. A reviewer then:
  approve  -> the suggestion was right
  reject   -> the suggestion was wrong
  correct  -> the human supplies the right runbook; Plumb learns from it (retriever.add_ticket)
"""
import json
import sqlite3


class ReviewQueue:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT, body TEXT, result TEXT,
            status TEXT DEFAULT 'pending', reviewer_note TEXT, corrected_runbook TEXT)""")

    def add(self, result):
        cur = self.db.execute("INSERT INTO queue (subject, body, result) VALUES (?,?,?)",
                              (result["subject"], result["body"], json.dumps(result)))
        self.db.commit()
        return cur.lastrowid

    def pending(self):
        rows = self.db.execute("SELECT * FROM queue WHERE status='pending' ORDER BY id").fetchall()
        return [self._row(r) for r in rows]

    def get(self, item_id):
        r = self.db.execute("SELECT * FROM queue WHERE id=?", (item_id,)).fetchone()
        return self._row(r) if r else None

    def review(self, item_id, decision, note="", corrected_runbook=None):
        if decision not in ("approve", "reject", "correct"):
            raise ValueError("decision must be approve, reject or correct")
        if decision == "correct" and not corrected_runbook:
            raise ValueError("a correction needs the right runbook")
        status = {"approve": "approved", "reject": "rejected", "correct": "corrected"}[decision]
        cur = self.db.execute("UPDATE queue SET status=?, reviewer_note=?, corrected_runbook=? "
                              "WHERE id=? AND status='pending'", (status, note, corrected_runbook, item_id))
        self.db.commit()
        return cur.rowcount == 1  # False if it was already reviewed (no double review)

    @staticmethod
    def _row(r):
        d = dict(r)
        d["result"] = json.loads(d["result"])
        return d