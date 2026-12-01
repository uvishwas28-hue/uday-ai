function statusTone(status) {
  if (status === "completed") return "text-emerald-300 border-emerald-400/20 bg-emerald-500/10";
  if (status === "running" || status === "pending") return "text-cyan-300 border-cyan-400/20 bg-cyan-500/10";
  if (status === "failed" || status === "blocked") return "text-rose-300 border-rose-400/20 bg-rose-500/10";
  return "text-slate-300 border-slate-700 bg-slate-900/50";
}

export default function CommandStatusPanel({ events }) {
  const items = events.length
    ? events
    : [
        {
          id: "idle",
          title: "No command executed",
          detail: "Command validation and Windows automation are in Phase 6 (allowlisted actions, preview, confirmation, emergency stop). AI intent parsing comes in later phases.",
          status: "idle",
          time: "—"
        }
      ];

  return (
    <div className="rounded-2xl border border-cyan-400/20 bg-slate-950/40 p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-white">Command Execution Status</h3>
        <span className="text-xs text-slate-400">Real-time event log</span>
      </div>
      <div className="space-y-2">
        {items.slice(0, 6).map((item, idx) => (
          <div key={item.id || idx} className={`rounded-xl border px-3 py-2 ${statusTone(item.status)}`}>
            <div className="flex items-center justify-between gap-2">
              <p className="text-sm font-medium">{item.title}</p>
              <span className="text-[11px] uppercase tracking-wide opacity-80">{item.status}</span>
            </div>
            {item.detail ? <p className="mt-1 text-xs opacity-90">{item.detail}</p> : null}
            <p className="mt-1 text-[11px] opacity-70">{item.time || "—"}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
