// These types describe the JSON the Plumb backend sends. If the backend changes, change them here.

export type DecisionAction = "auto_suggest" | "human_review" | "escalate";

export interface Classification {
  module: string;
  priority: string;
  type: string;
  confidence: number;
  reason: string;
  method: string;
}

export interface Source {
  type: "runbook" | "ticket";
  id: string;
  score: number;
}

export interface Suggestion {
  suggestion: string[] | null;
  sources: Source[];
  support: number;
  provider: string;
  reason: string;
}

export interface Decision {
  action: DecisionAction;
  reasons: string[];
}

export interface ProposedAction {
  id: number;
  name: string;
  params: Record<string, string>;
  status: string;
}

export interface TriageResult {
  subject: string;
  body: string;
  classification: Classification;
  suggestion: Suggestion;
  decision: Decision;
  queue_id?: number;
  proposed_action: ProposedAction | null;
  action_note?: string;
}

export interface QueueItem {
  id: number;
  subject: string;
  body: string;
  result: TriageResult;
  status: string;
}

export interface ActionItem {
  id: number;
  subject: string;
  body: string;
  action: string;
  params: Record<string, string>;
  status: "proposed" | "executing" | "resolved" | "failed" | "rejected";
  audit: string[];
}

export interface Metrics {
  total: number;
  auto_suggest: number;
  human_review: number;
  escalate: number;
  auto_suggest_pct: number;
  human_review_pct: number;
  escalate_pct: number;
  queue_pending: number;
  actions: { proposed: number; resolved: number; failed: number; rejected: number };
}
