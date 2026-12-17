import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { ActionsPanel } from "./components/ActionsPanel";
import { MetricsBar } from "./components/MetricsBar";
import { QueuePanel } from "./components/QueuePanel";
import { SubmitPanel } from "./components/SubmitPanel";
import type { ActionItem, Metrics, QueueItem } from "./types";

export default function App() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [queue, setQueue] = useState<QueueItem[]>([]);
  const [actions, setActions] = useState<ActionItem[]>([]);
  const [runbooks, setRunbooks] = useState<string[]>([]);
  const [approver, setApprover] = useState("reviewer");
  const [offline, setOffline] = useState(false);

  // Reload everything the page shows. Called after every change.
  const refresh = useCallback(async () => {
    try {
      const [m, q, a] = await Promise.all([api.metrics(), api.queue(), api.actions()]);
      setMetrics(m);
      setQueue(q);
      setActions(a);
      setOffline(false);
    } catch {
      setOffline(true);
    }
  }, []);

  useEffect(() => {
    refresh();
    api.runbooks().then(setRunbooks).catch(() => setOffline(true));
  }, [refresh]);

  return (
    <main>
      <header>
        <div>
          <h1>Plumb</h1>
          <p className="muted">Ticket triage with a human in the loop. Synthetic data, mock ERP.</p>
        </div>
        <label className="who">
          Reviewer name
          <input value={approver} onChange={(e) => setApprover(e.target.value)} />
        </label>
      </header>

      {offline && (
        <p className="error" role="alert">
          Cannot reach the Plumb backend. Start it with <code>uvicorn backend.main:app --reload</code> in D:\Plumb.
        </p>
      )}

      <MetricsBar m={metrics} />

      <div className="grid">
        <SubmitPanel onDone={refresh} />
        <div className="stack">
          <QueuePanel items={queue} runbooks={runbooks} onDone={refresh} />
          <ActionsPanel items={actions} approver={approver} onDone={refresh} />
        </div>
      </div>
    </main>
  );
}
