import { useState } from "react";
import { api } from "../api";
import type { QueueItem } from "../types";
import { DecisionBadge } from "./Badges";

export function QueuePanel({ items, runbooks, onDone }: { items: QueueItem[]; runbooks: string[]; onDone: () => void }) {
  return (
    <section className="panel">
      <h2>Review queue <span className="count">{items.length}</span></h2>
      {items.length === 0 && <p className="muted">Nothing waiting. Submit a vague ticket to see one appear.</p>}
      {items.map((it) => (
        <QueueCard key={it.id} item={it} runbooks={runbooks} onDone={onDone} />
      ))}
    </section>
  );
}

function QueueCard({ item, runbooks, onDone }: { item: QueueItem; runbooks: string[]; onDone: () => void }) {
  const [correcting, setCorrecting] = useState(false);
  const [runbook, setRunbook] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const r = item.result;

  async function act(decision: "approve" | "reject" | "correct") {
    setError("");
    try {
      await api.review(item.id, decision, note, decision === "correct" ? runbook : undefined);
      onDone();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    }
  }

  return (
    <article className="card">
      <div className="row">
        <b>#{item.id} {item.subject}</b>
        <DecisionBadge action={r.decision.action} />
      </div>
      <p>{item.body}</p>
      <p className="muted">Why a human: {r.decision.reasons.join("; ")}</p>
      {r.suggestion.suggestion && (
        <details>
          <summary>Suggested steps</summary>
          <ol>{r.suggestion.suggestion.map((s, i) => <li key={i}>{s}</li>)}</ol>
        </details>
      )}
      {!correcting ? (
        <div className="buttons">
          <button onClick={() => act("approve")} disabled={!r.suggestion.suggestion}>Suggestion is right</button>
          <button onClick={() => act("reject")}>Suggestion is wrong</button>
          <button onClick={() => setCorrecting(true)}>Correct it…</button>
        </div>
      ) : (
        <div className="correct">
          <label>
            Right runbook
            <select value={runbook} onChange={(e) => setRunbook(e.target.value)}>
              <option value="">Choose…</option>
              {runbooks.map((k) => <option key={k} value={k}>{k}</option>)}
            </select>
          </label>
          <label>
            What fixed it
            <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="One line, becomes the resolution" />
          </label>
          <div className="buttons">
            <button className="primary" disabled={!runbook} onClick={() => act("correct")}>Save correction</button>
            <button onClick={() => setCorrecting(false)}>Cancel</button>
          </div>
        </div>
      )}
      {error && <p className="error" role="alert">{error}</p>}
    </article>
  );
}
