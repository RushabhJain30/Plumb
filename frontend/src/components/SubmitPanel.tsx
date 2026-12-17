import { useState } from "react";
import { api } from "../api";
import type { TriageResult } from "../types";
import { Confidence, DecisionBadge } from "./Badges";

const SAMPLES = [
  { name: "Password expired", subject: "Password expired", body: "my password has expired and the new one is not accepted. id EMP324" },
  { name: "Role request", subject: "Need access to finance report role", body: "please give me the finance reporting role. my manager approved. user EMP464" },
  { name: "PO stuck", subject: "PO not getting released", body: "Purchase order 4577489633 is stuck waiting for release. The approver is on leave." },
  { name: "Payment run (P1)", subject: "Payment run failed", body: "Payment run failed for vendors, bank details error" },
  { name: "Vague", subject: "Issue", body: "please check" },
];

export function SubmitPanel({ onDone }: { onDone: () => void }) {
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<TriageResult | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      setResult(await api.triage(subject, body));
      onDone();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel">
      <h2>Submit a ticket</h2>
      <div className="chips" aria-label="Sample tickets">
        {SAMPLES.map((s) => (
          <button key={s.name} type="button" className="chip" onClick={() => { setSubject(s.subject); setBody(s.body); }}>
            {s.name}
          </button>
        ))}
      </div>
      <form onSubmit={submit}>
        <label>
          Subject
          <input value={subject} onChange={(e) => setSubject(e.target.value)} required />
        </label>
        <label>
          Description
          <textarea rows={4} value={body} onChange={(e) => setBody(e.target.value)} required />
        </label>
        <button className="primary" disabled={busy}>{busy ? "Working…" : "Triage ticket"}</button>
      </form>
      {error && <p className="error" role="alert">{error}</p>}
      {result && <ResultView r={result} />}
    </section>
  );
}

function ResultView({ r }: { r: TriageResult }) {
  const c = r.classification;
  return (
    <div className="result">
      <div className="row">
        <DecisionBadge action={r.decision.action} />
        <span className="muted">{r.decision.reasons.join(" · ")}</span>
      </div>
      <dl className="facts">
        <div><dt>Module</dt><dd>{c.module}</dd></div>
        <div><dt>Priority</dt><dd>{c.priority}</dd></div>
        <div><dt>Type</dt><dd>{c.type}</dd></div>
        <div><dt>Confidence</dt><dd><Confidence value={c.confidence} /></dd></div>
      </dl>
      <h3>Suggested fix</h3>
      {r.suggestion.suggestion ? (
        <ol>{r.suggestion.suggestion.map((s, i) => <li key={i}>{s}</li>)}</ol>
      ) : (
        <p className="muted">No suggestion: {r.suggestion.reason}.</p>
      )}
      {r.suggestion.sources.length > 0 && (
        <p className="sources">
          Sources:{" "}
          {r.suggestion.sources.map((s) => (
            <span key={s.type + s.id} className="source">{s.type === "runbook" ? "runbook" : "ticket"} {s.id} ({s.score})</span>
          ))}
        </p>
      )}
      {r.proposed_action ? (
        <p className="note">
          Proposed ERP action <b>{r.proposed_action.name}</b> ({Object.values(r.proposed_action.params).join(", ")}). Approve it in the
          “ERP actions” panel. Nothing has been run yet.
        </p>
      ) : (
        <p className="muted">No ERP action proposed: {r.action_note}.</p>
      )}
      {r.queue_id !== undefined && <p className="note">Added to the review queue as #{r.queue_id}.</p>}
    </div>
  );
}
