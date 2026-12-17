import { useState } from "react";
import { api } from "../api";
import type { ActionItem } from "../types";
import { StatusBadge } from "./Badges";

const PRETTY: Record<string, string> = {
  reset_password: "Reset password",
  assign_role: "Assign role",
  release_po: "Release purchase order",
};

export function ActionsPanel({ items, approver, onDone }: { items: ActionItem[]; approver: string; onDone: () => void }) {
  const [error, setError] = useState("");

  async function run(fn: () => Promise<unknown>) {
    setError("");
    try {
      await fn();
      onDone();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    }
  }

  const shown = [...items].reverse();
  return (
    <section className="panel">
      <h2>ERP actions <span className="count">{items.filter((a) => a.status === "proposed").length}</span></h2>
      <p className="muted small">Plumb only proposes. Nothing touches the mock ERP until you approve.</p>
      {shown.length === 0 && <p className="muted">No actions yet. Submit the “Password expired” sample.</p>}
      {shown.map((a) => (
        <article className="card" key={a.id}>
          <div className="row">
            <b>{PRETTY[a.action] ?? a.action}: {Object.values(a.params).join(", ")}</b>
            <StatusBadge status={a.status} />
          </div>
          <p className="muted">From ticket: {a.subject}</p>
          {a.status === "proposed" && (
            <div className="buttons">
              <button className="primary" onClick={() => run(() => api.approveAction(a.id, approver))}>Approve and run</button>
              <button onClick={() => run(() => api.rejectAction(a.id, approver))}>Reject</button>
            </div>
          )}
          <details>
            <summary>Audit trail</summary>
            <ul>{a.audit.map((e, i) => <li key={i}>{e}</li>)}</ul>
          </details>
        </article>
      ))}
      {error && <p className="error" role="alert">{error}</p>}
    </section>
  );
}
