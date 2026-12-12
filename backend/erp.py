"""Mock ERP (Step 7). A tiny fake business system so Plumb can DO things safely.

Nothing here touches a real system. State lives in memory. Each action returns a
confirmation, and verify() reads the state back independently, so Plumb never marks
a ticket resolved on its own say-so.
"""
import csv
import re

APPROVED_ROLES = {"finance reporting"}
USER_RE = re.compile(r"(emp|rj)(\d+)", re.I)
PO_RE = re.compile(r"\b(\d{10})\b")


class ERPError(Exception):
    pass


def normalise_user(prefix, digits):
    return f"{prefix.upper()}{digits}"


class MockERP:
    def __init__(self, users=(), pos=()):
        self.users = {u: {"locked": False, "must_change_password": False, "roles": set()} for u in users}
        self.pos = {p: {"status": "blocked"} for p in pos}

    @classmethod
    def seed_from_csv(cls, path):
        """Create the users and purchase orders that appear in the demo tickets."""
        users, pos = set(), set()
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                text = r["subject"] + " " + r["body"]
                users |= {normalise_user(*m) for m in USER_RE.findall(text)}
                pos |= set(PO_RE.findall(text))
        return cls(users, pos)

    # ---- actions: each one returns a confirmation or raises ERPError ----
    def reset_password(self, user):
        if user not in self.users:
            raise ERPError(f"unknown user {user}")
        self.users[user].update(must_change_password=True, locked=False)
        return {"user": user, "password_reset": True}

    def assign_role(self, user, role):
        if user not in self.users:
            raise ERPError(f"unknown user {user}")
        if role not in APPROVED_ROLES:
            raise ERPError(f"role '{role}' is not on the approved list")
        self.users[user]["roles"].add(role)
        return {"user": user, "role": role}

    def release_po(self, po):
        if po not in self.pos:
            raise ERPError(f"unknown purchase order {po}")
        self.pos[po]["status"] = "released"
        return {"po": po, "status": "released"}

    # ---- independent read-back used to confirm an action really happened ----
    def verify(self, action, params):
        if action == "reset_password":
            u = self.users.get(params["user"])
            return bool(u and u["must_change_password"] and not u["locked"])
        if action == "assign_role":
            u = self.users.get(params["user"])
            return bool(u and params["role"] in u["roles"])
        if action == "release_po":
            p = self.pos.get(params["po"])
            return bool(p and p["status"] == "released")
        return False

    def run(self, action, params):
        return getattr(self, action)(**params)