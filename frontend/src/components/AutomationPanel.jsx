import { useEffect, useMemo, useState } from "react";

function riskClasses(risk) {
  if (risk === "high") return "text-rose-200 border-rose-400/30 bg-rose-500/10";
  if (risk === "medium") return "text-amber-200 border-amber-400/30 bg-amber-500/10";
  return "text-emerald-200 border-emerald-400/30 bg-emerald-500/10";
}

export default function AutomationPanel({
  actions,
  actionsLoading,
  actionsError,
  automationStatus,
  previewData,
  pendingConfirmationId,
  lastResult,
  lastError,
  onRefresh,
  onPreview,
  onExecute,
  onConfirm,
  onStop,
  onResume,
  busy
}) {
  const [selectedId, setSelectedId] = useState("");
  const [params, setParams] = useState({});

  const selected = useMemo(() => actions.find((a) => a.id === selectedId) || null, [actions, selectedId]);

  useEffect(() => {
    if (!selectedId && actions.length > 0) {
      setSelectedId(actions[0].id);
    }
  }, [actions, selectedId]);

  useEffect(() => {
    if (!selected) return;
    const next = {};
    for (const p of selected.params || []) {
      if (p.default !== undefined && p.default !== null) next[p.name] = String(p.default);
      else next[p.name] = "";
    }
    setParams(next);
  }, [selectedId]); // reset when action changes

  function updateParam(name, value) {
    setParams((prev) => ({ ...prev, [name]: value }));
  }

  function buildParams() {
    const out = {};
    for (const p of selected?.params || []) {
      const raw = params[p.name];
      if (raw === "" || raw === undefined || raw === null) continue;
      out[p.name] = p.type === "integer" ? Number(raw) : raw;
    }
    return out;
  }

  const stopped = !!automationStatus?.emergency_stop;

  return (
    <div className="rounded-2xl border border-cyan-400/20 bg-slate-950/40 p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-white">Windows Automation &amp; Permissions</h3>
          <p className="text-xs text-slate-400">
            Allowlisted actions only. The backend validates inputs, shows previews, requires explicit token-based confirmation for sensitive actions, and records an audit trail.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onRefresh}
            className="rounded-lg bg-slate-800 px-3 py-1.5 text-xs text-slate-100 ring-1 ring-slate-700 hover:bg-slate-700"
          >
            Refresh
          </button>
          {!stopped ? (
            <button
              type="button"
              onClick={onStop}
              className="rounded-lg bg-rose-500/20 px-3 py-1.5 text-xs font-medium text-rose-100 ring-1 ring-rose-400/30 hover:bg-rose-500/30"
            >
              Emergency Stop
            </button>
          ) : (
            <button
              type="button"
              onClick={onResume}
              className="rounded-lg bg-emerald-500/20 px-3 py-1.5 text-xs font-medium text-emerald-100 ring-1 ring-emerald-400/30 hover:bg-emerald-500/30"
            >
              Resume Automation
            </button>
          )}
        </div>
      </div>

      <div className="mb-3 grid gap-2 sm:grid-cols-4">
        <div className="rounded-lg border border-slate-800 bg-slate-900/50 px-3 py-2 text-xs text-slate-300">
          Status: <span className={stopped ? "text-rose-300" : "text-emerald-300"}>{stopped ? "STOPPED" : "Ready"}</span>
        </div>
        <div className="rounded-lg border border-slate-800 bg-slate-900/50 px-3 py-2 text-xs text-slate-300">
          Allowlisted actions: <span className="text-cyan-200">{actions.length}</span>
        </div>
        <div className="rounded-lg border border-slate-800 bg-slate-900/50 px-3 py-2 text-xs text-slate-300">
          Pending confirmations: <span className="text-amber-200">{automationStatus?.pending_confirmations ?? 0}</span>
        </div>
        <div className="rounded-lg border border-slate-800 bg-slate-900/50 px-3 py-2 text-xs text-slate-300">
          Audit events: <span className="text-cyan-200">{automationStatus?.audit_count ?? 0}</span>
        </div>
      </div>

      {actionsError ? (
        <div className="mb-3 rounded-lg border border-rose-400/20 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">{actionsError}</div>
      ) : null}
      {lastError ? (
        <div className="mb-3 rounded-lg border border-rose-400/20 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">{lastError}</div>
      ) : null}
      {stopped ? (
        <div className="mb-3 rounded-lg border border-rose-400/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-100">
          Emergency stop is active. New automation actions are blocked until you click <strong>Resume Automation</strong>.
        </div>
      ) : null}

      <div className="grid gap-3 lg:grid-cols-[1fr_1fr]">
        <div className="space-y-2">
          <label className="flex flex-col gap-1 text-xs text-slate-300">
            <span>Select allowlisted action</span>
            <select
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-900/70 px-3 py-2 text-sm text-slate-100 focus:border-cyan-400/50 focus:outline-none"
              disabled={actionsLoading || actions.length === 0}
            >
              {actions.length === 0 ? <option value="">No actions loaded</option> : null}
              {actions.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.title} [{a.risk}] {a.requires_confirmation ? "(confirm)" : ""}
                </option>
              ))}
            </select>
          </label>

          {selected ? (
            <div className={`rounded-lg border px-3 py-2 text-xs ${riskClasses(selected.risk)}`}>
              <div className="font-medium">{selected.title}</div>
              <div className="mt-1 opacity-90">{selected.description}</div>
              <div className="mt-1 opacity-80">ID: {selected.id} · Risk: {selected.risk} · Confirmation: {selected.requires_confirmation ? "required" : "not required"}</div>
            </div>
          ) : null}

          {(selected?.params || []).length > 0 ? (
            <div className="space-y-2 rounded-lg border border-slate-800 bg-slate-900/40 p-3">
              <div className="text-xs font-medium text-slate-200">Parameters</div>
              {selected.params.map((p) => (
                <label key={p.name} className="flex flex-col gap-1 text-xs text-slate-300">
                  <span>{p.label || p.name}{p.required ? " *" : ""}</span>
                  <input
                    value={params[p.name] ?? ""}
                    onChange={(e) => updateParam(p.name, e.target.value)}
                    placeholder={p.type === "integer" ? "e.g. 60" : ""}
                    className="rounded border border-slate-700 bg-slate-950 px-2 py-2 text-sm text-slate-100 focus:border-cyan-400/50 focus:outline-none"
                  />
                </label>
              ))}
            </div>
          ) : (
            <div className="rounded-lg border border-slate-800 bg-slate-900/40 p-3 text-xs text-slate-400">No parameters required for this action.</div>
          )}

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => selected && onPreview(selected.id, buildParams())}
              disabled={!selected || busy}
              className="rounded-lg bg-cyan-500/20 px-3 py-2 text-xs font-medium text-cyan-100 ring-1 ring-cyan-400/30 hover:bg-cyan-500/30 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Preview Action
            </button>
            <button
              type="button"
              onClick={() => selected && onExecute(selected.id, buildParams(), false)}
              disabled={!selected || busy || stopped || (selected?.requires_confirmation ?? false)}
              className="rounded-lg bg-emerald-500/20 px-3 py-2 text-xs font-medium text-emerald-100 ring-1 ring-emerald-400/30 hover:bg-emerald-500/30 disabled:cursor-not-allowed disabled:opacity-40"
              title={selected?.requires_confirmation ? "Sensitive action: preview and use token-based confirmation" : "Execute allowlisted action (no confirmation required)"}
            >
              Execute (No Confirmation)
            </button>
            <button
              type="button"
              onClick={() => pendingConfirmationId && onConfirm(pendingConfirmationId)}
              disabled={!pendingConfirmationId || busy || stopped}
              className="rounded-lg bg-amber-500/20 px-3 py-2 text-xs font-medium text-amber-100 ring-1 ring-amber-400/30 hover:bg-amber-500/30 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Confirm & Execute
            </button>
          </div>
          {selected?.requires_confirmation ? (
            <p className="text-xs text-amber-200/90">This action requires confirmation: click <strong>Preview Action</strong> first, review details, then click <strong>Confirm & Execute</strong>.</p>
          ) : null}
        </div>

        <div className="space-y-2">
          <div className="rounded-lg border border-slate-800 bg-slate-900/40 p-3">
            <div className="mb-1 text-xs font-semibold text-slate-200">Action Preview (what will happen)</div>
            {previewData ? (
              <pre className="max-h-52 overflow-auto whitespace-pre-wrap break-words text-[11px] leading-relaxed text-slate-300">{JSON.stringify(previewData, null, 2)}</pre>
            ) : (
              <div className="text-xs text-slate-400">No preview yet. Select an action and click <strong>Preview Action</strong>.</div>
            )}
            {pendingConfirmationId ? (
              <div className="mt-2 rounded border border-amber-400/20 bg-amber-500/10 px-2 py-1 text-[11px] text-amber-100">
                Pending confirmation ID: <code>{pendingConfirmationId}</code>
              </div>
            ) : null}
          </div>

          <div className="rounded-lg border border-slate-800 bg-slate-900/40 p-3">
            <div className="mb-1 text-xs font-semibold text-slate-200">Last Execution Result</div>
            {lastResult ? (
              <pre className="max-h-52 overflow-auto whitespace-pre-wrap break-words text-[11px] leading-relaxed text-slate-300">{JSON.stringify(lastResult, null, 2)}</pre>
            ) : (
              <div className="text-xs text-slate-400">No action executed yet.</div>
            )}
          </div>

          <div className="rounded-lg border border-slate-800 bg-slate-900/40 p-3">
            <div className="mb-1 text-xs font-semibold text-slate-200">Security Audit (Recent)</div>
            {Array.isArray(automationStatus?.recent_audit) && automationStatus.recent_audit.length > 0 ? (
              <div className="max-h-52 space-y-1 overflow-auto text-[11px] text-slate-300">
                {automationStatus.recent_audit.slice(0, 8).map((evt) => (
                  <div key={evt.id || `${evt.timestamp}-${evt.type}`} className="rounded border border-slate-800 bg-slate-950/40 px-2 py-1">
                    <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5">
                      <span className="text-cyan-200">{evt.type}</span>
                      <span className={evt.status === "completed" || evt.status === "ready" || evt.status === "resumed" ? "text-emerald-300" : evt.status === "blocked" || evt.status === "denied" || evt.status === "failed" ? "text-rose-300" : "text-slate-300"}>
                        {evt.status}
                      </span>
                      {evt.action_id ? <span className="text-slate-400">{evt.action_id}</span> : null}
                    </div>
                    {evt.message ? <div className="mt-0.5 text-slate-400">{evt.message}</div> : null}
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-xs text-slate-400">No audit events yet. Preview or execute an allowlisted action to see security logs.</div>
            )}
          </div>

          <div className="rounded-lg border border-slate-800 bg-slate-950/50 p-3 text-xs text-slate-400">
            Security: only predefined allowlisted actions can run. No arbitrary AI-generated terminal commands. Always review preview before confirming. Use Emergency Stop to block new executions.
          </div>
        </div>
      </div>
    </div>
  );
}
