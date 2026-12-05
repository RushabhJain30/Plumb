# Plumb

**AI triage for enterprise support tickets, with a human in the loop.**

Plumb reads a support ticket, works out what kind of problem it is, finds similar past tickets and runbooks, suggests a fix with sources, and, for a small set of safe request types, proposes an action that a person must approve. Unclear tickets go to a human review queue, and the corrections feed back into the knowledge base.

> **All data in this project is synthetic.** No real company, client, system or person is represented, and the ERP system is a small mock service.

## Status: work in progress

I am building this step by step and keeping this table honest.

| Step | What | Status |
|---|---|---|
| 1 | Project setup, `/health` API, first test | Done |
| 2 | Synthetic tickets (200) and runbooks (15) | Done |
| 3 | Ticket classifier (rules, then LLM) | Next |
| 4 | Retriever (TF-IDF) | Planned |
| 5 | Suggested fixes with sources | Planned |
| 6 | Decision engine, review queue, approval step | Planned |
| 7 | Mock ERP and action executor | Planned |
| 8 | Accuracy report on held-out tickets | Planned |
| 9 | TypeScript dashboard | Planned |
| 10 | Demo and write-up | Planned |

## How it works

```
ticket -> classify -> find similar tickets and runbooks -> suggest fix
       -> confident and allowed?  yes: propose action (needs approval) -> mock ERP
                                  no:  human review queue
```

The decision step is plain code, not the LLM, so text inside a ticket cannot change the rules.

Full design, diagrams, data model, safety notes and evaluation plan: **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**

## Tech stack

Python, FastAPI, SQLite, scikit-learn (TF-IDF), Ollama (local Llama 3, switchable), React + TypeScript, pytest.

## Run it (current state)

```bash
python -m venv .venv
# Windows PowerShell:  .venv\Scripts\Activate.ps1
# Mac / Linux:         source .venv/bin/activate

pip install fastapi "uvicorn[standard]" pytest

python generate_data.py          # creates data/tickets.csv and data/runbooks/
uvicorn backend.main:app --reload
# open http://127.0.0.1:8000/health  and  http://127.0.0.1:8000/docs
pytest
```

## Data

`generate_data.py` creates 200 synthetic tickets (140 for the knowledge base, 60 held out for evaluation) and 15 runbooks. About a quarter of the tickets are deliberately vague. The data is reproducible: the same seed gives the same files.

## Evaluation (planned)

Accuracy will be measured only on the 60 held-out tickets that the system never uses for retrieval or tuning. Results, including failures, will go in `docs/results.md`.

## Author

Rushabh Jain | [LinkedIn](https://linkedin.com/in/rushabhjain30) | [LeetCode](https://leetcode.com/u/Rushabh_Jain1)