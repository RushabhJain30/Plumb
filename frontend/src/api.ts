import type { ActionItem, Metrics, QueueItem, TriageResult } from "./types";

// Where the backend runs. Change with a .env file:  VITE_API=http://127.0.0.1:8000
const BASE: string = import.meta.env.VITE_API ?? "http://127.0.0.1:8000";

async function request<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(BASE + path, {
    method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error(detail.detail ?? `Request failed (${res.status})`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  triage: (subject: string, body: string) => request<TriageResult>("/triage", { subject, body }),
  metrics: () => request<Metrics>("/metrics"),
  queue: () => request<QueueItem[]>("/queue"),
  runbooks: () => request<string[]>("/runbooks"),
  review: (id: number, decision: "approve" | "reject" | "correct", note = "", corrected_runbook?: string) =>
    request<{ id: number; status: string }>(`/queue/${id}/review`, { decision, note, corrected_runbook }),
  actions: () => request<ActionItem[]>("/actions"),
  approveAction: (id: number, approver: string) => request<ActionItem>(`/actions/${id}/approve`, { approver }),
  rejectAction: (id: number, approver: string) =>
    request<{ id: number; status: string }>(`/actions/${id}/reject`, { approver }),
};
