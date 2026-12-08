"""TF-IDF retriever (Step 4).

Given a new ticket, find the most similar past tickets and the most relevant runbooks.
Only 'history' tickets are searchable. 'eval' tickets are never used here.
"""
import csv
import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DATA = Path(__file__).resolve().parent.parent / "data"


def clean(text):
    """Remove noise that carries no meaning for matching: long numbers, ids, punctuation."""
    text = text.lower()
    text = re.sub(r"\b(mat-\d+|p\d{3}|rj\d+|emp\d+|\d+)\b", " ", text)
    return re.sub(r"[^a-z\s]", " ", text)


class Retriever:
    def __init__(self, data_dir=DATA):
        self.tickets = self._load_history(Path(data_dir) / "tickets.csv")
        self.runbooks = self._load_runbooks(Path(data_dir) / "runbooks")

        # one vectoriser for tickets, one for runbooks, each fitted on its own texts
        self.t_vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
        self.t_matrix = self.t_vec.fit_transform([clean(t["text"]) for t in self.tickets])
        self.r_vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
        self.r_matrix = self.r_vec.fit_transform([clean(r["text"]) for r in self.runbooks])

    @staticmethod
    def _load_history(path):
        with open(path, newline="", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r["split"] == "history"]
        return [{"id": r["id"], "text": r["subject"] + " " + r["body"], "runbook": r["true_runbook"],
                 "resolution": r["true_resolution"]} for r in rows]

    @staticmethod
    def _load_runbooks(folder):
        out = []
        for p in sorted(folder.glob("*.md")):
            out.append({"key": p.stem, "text": p.read_text(encoding="utf-8")})
        return out

    def add_ticket(self, ticket_id, text, runbook, resolution):
        """Learn from a human correction: the corrected ticket joins the knowledge base."""
        self.tickets.append({"id": ticket_id, "text": text, "runbook": runbook, "resolution": resolution})
        self.t_matrix = self.t_vec.fit_transform([clean(t["text"]) for t in self.tickets])

    def search(self, text, k_tickets=3, k_runbooks=2):
        q = clean(text)
        t_scores = cosine_similarity(self.t_vec.transform([q]), self.t_matrix)[0]
        r_scores = cosine_similarity(self.r_vec.transform([q]), self.r_matrix)[0]
        t_top = t_scores.argsort()[::-1][:k_tickets]
        r_top = r_scores.argsort()[::-1][:k_runbooks]
        return {
            "tickets": [{**self.tickets[i], "score": round(float(t_scores[i]), 3)} for i in t_top],
            "runbooks": [{"key": self.runbooks[i]["key"], "score": round(float(r_scores[i]), 3)} for i in r_top],
            "best_score": round(float(max(t_scores.max(), r_scores.max())), 3),
        }