import type { DecisionAction } from "../types";

const LABEL: Record<DecisionAction, string> = {
  auto_suggest: "Auto-suggest",
  human_review: "Needs human review",
  escalate: "Escalated (P1)",
};

// Colour AND text, so the meaning never depends on colour alone.
export function DecisionBadge({ action }: { action: DecisionAction }) {
  return <span className={`badge badge-${action}`}>{LABEL[action]}</span>;
}

export function StatusBadge({ status }: { status: string }) {
  return <span className={`badge status-${status}`}>{status}</span>;
}

export function Confidence({ value }: { value: number }) {
  return (
    <span className="conf" title={`confidence ${value}`}>
      <span className="conf-bar">
        <span style={{ width: `${Math.round(value * 100)}%` }} />
      </span>
      {value.toFixed(2)}
    </span>
  );
}
