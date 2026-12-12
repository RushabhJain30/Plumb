"""Approval-gated actions (Step 7).

The safety rules, in plain words:
1. The action comes from an ALLOW-LIST, chosen by the retrieved runbook. Never from ticket text.
2. Parameters (user id, PO number, role) are pulled out of the ticket by strict patterns.
   If they are missing or ambiguous, Plumb proposes nothing.
3. A proposal does NOTHING to the ERP. A human must approve first.
4. A ticket is 'resolved' only if the ERP confirms by independent read-back.
5. Every step is written to an audit trail.
"""
import json
import re
import sqlite3

from backend.erp import APPROVED_ROLES, ERPError, PO_RE, USER_RE, normalise_user

# runbook -> ERP action. Anything not listed here can never be executed.
ALLOWED = {
    "password_reset": "reset_password",
    "role_assignment": "assign_role",
    "stuck_po_release": "release_po",
}
APPROVAL_RE = re.compile(r"manager approved|approved by|approval attached", re.I)


def extract_params(runbook, text):
    """Return (action, params, None) or (None, None, reason_for_refusing)."""
    action = ALLOWED.get(runbook)
    if action is None:
        return None, None, f"runbook '{runbook}' has no automated action"

    if action in ("reset_password", "assign_role"):
        users = {normalise_user(*m) for m in USER_RE.findall(text)}
        if len(users) != 1:
            return None, None, "need exactly one user id in the ticket (found %d)" % len(users)
        user = users.pop()
        if action == "reset_password":
            return action, {"user": user}, None
        roles = [r for r in APPROVED_ROLES if r in text.lower()]
        if not roles:
            return None, None, "requested role is not on the approved list"
        if not APPROVAL_RE.search(text):
            return None, None, "no manager approval mentioned in the ticket"
        return action, {"user": user, "role": roles[0]}, None

    pos = set(PO_RE.findall(text))
    if len(pos) != 1:
        return None, None, "need exactly one purchase order number (found %d)" % len(pos)
    return action, {"po": pos.pop()}, None


class ActionStore:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS actions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, subject TEXT, body TEXT,
            action TEXT, params TEXT, status TEXT, audit TEXT)""")

    def _log(self, item_id, event):
        row = self.db.execute("SELECT audit FROM actions WHERE id=?", (item_id,)).fetchone()
        trail = json.loads(row["audit"]) + [event]
        self.db.execute("UPDATE actions SET audit=? WHERE id=?", (json.dumps(trail), item_id))

    def propose(self, subject, body, action, params):
        cur = self.db.execute(
            "INSERT INTO actions (subject, body, action, params, status, audit) VALUES (?,?,?,?,?,?)",
            (subject, body, action, json.dumps(params), "proposed", json.dumps(["proposed"])))
        self.db.commit()
        return cur.lastrowid

    def get(self, item_id):
        r = self.db.execute("SELECT * FROM actions WHERE id=?", (item_id,)).fetchone()
        return self._row(r) if r else None

    def list(self):
        return [self._row(r) for r in self.db.execute("SELECT * FROM actions ORDER BY id")]

    def reject(self, item_id, who):
        cur = self.db.execute("UPDATE actions SET status='rejected' WHERE id=? AND status='proposed'", (item_id,))
        if cur.rowcount == 1:
            self._log(item_id, f"rejected by {who}")
        self.db.commit()
        return cur.rowcount == 1

    def approve(self, item_id, who, erp):
        """Approve and execute. Returns the updated item, or None if it was not 'proposed'."""
        # claim it first so two approvals can never both run
        cur = self.db.execute("UPDATE actions SET status='executing' WHERE id=? AND status='proposed'", (item_id,))
        if cur.rowcount != 1:
            return None
        item = self.get(item_id)
        self._log(item_id, f"approved by {who}")
        try:
            erp.run(item["action"], item["params"])
            confirmed = erp.verify(item["action"], item["params"])
            status = "resolved" if confirmed else "failed"
            self._log(item_id, "ERP confirmed" if confirmed else "ERP did not confirm")
        except ERPError as e:
            status = "failed"
            self._log(item_id, f"ERP error: {e}")
        self.db.execute("UPDATE actions SET status=? WHERE id=?", (status, item_id))
        self.db.commit()
        return self.get(item_id)

    @staticmethod
    def _row(r):
        d = dict(r)
        d["params"] = json.loads(d["params"])
        d["audit"] = json.loads(d["audit"])
        return d