import type { Metrics } from "../types";

const tickets = (n: number) => `${n} ticket${n === 1 ? "" : "s"}`;

function Tile({ label, value, note }: { label: string; value: string | number; note?: string }) {
  return (
    <div className="tile">
      <div className="tile-value">{value}</div>
      <div className="tile-label">{label}</div>
      {note && <div className="tile-note">{note}</div>}
    </div>
  );
}

export function MetricsBar({ m }: { m: Metrics | null }) {
  if (!m) return <div className="tiles muted">Loading metrics…</div>;
  return (
    <div className="tiles">
      <Tile label="Tickets processed" value={m.total} note="since the server started" />
      <Tile label="Auto-suggested" value={`${m.auto_suggest_pct}%`} note={tickets(m.auto_suggest)} />
      <Tile label="Sent to a human" value={`${m.human_review_pct}%`} note={tickets(m.human_review)} />
      <Tile label="Escalated (P1)" value={`${m.escalate_pct}%`} note={tickets(m.escalate)} />
      <Tile label="Waiting in queue" value={m.queue_pending} />
      <Tile
        label="Actions resolved"
        value={m.actions.resolved}
        note={`${m.actions.proposed} awaiting approval`}
      />
    </div>
  );
}
