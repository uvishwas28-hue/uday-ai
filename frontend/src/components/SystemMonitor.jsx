function formatPercent(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "N/A";
  return `${Number(value).toFixed(1)}%`;
}

export default function SystemMonitor({ wsStatus, metrics, metricsError }) {
  const cpu = metrics?.cpu;
  const memory = metrics?.memory;
  const platform = metrics?.platform;

  const cards = [
    {
      label: "CPU Usage",
      value: metrics ? formatPercent(cpu?.percent) : "Unavailable",
      hint: metrics ? `${cpu?.count_logical ?? "?"} logical cores` : "Start backend metrics API"
    },
    {
      label: "RAM Usage",
      value: metrics ? formatPercent(memory?.percent) : "Unavailable",
      hint: metrics
        ? `${memory?.used_gb ?? "?"} / ${memory?.total_gb ?? "?"} GB used`
        : "Start backend metrics API"
    },
    {
      label: "Platform",
      value: platform ? `${platform.system} ${platform.release}` : "Windows (target)",
      hint: platform?.machine || "Awaiting backend metrics"
    },
    {
      label: "Realtime Link",
      value: wsStatus,
      hint: metrics?.timestamp ? `Metrics: ${new Date(metrics.timestamp).toLocaleTimeString("en-IN")}` : "WebSocket status"
    }
  ];

  return (
    <div className="rounded-2xl border border-cyan-400/20 bg-slate-950/40 p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-white">System Monitoring</h3>
        <span className={`text-xs ${metrics ? "text-emerald-300" : "text-amber-300"}`}>
          {metrics ? "Live metrics (backend)" : "Metrics unavailable"}
        </span>
      </div>
      <div className="grid grid-cols-2 gap-2">
        {cards.map((card) => (
          <div key={card.label} className="rounded-xl border border-slate-800 bg-slate-900/60 p-3">
            <p className="text-[11px] uppercase tracking-wide text-slate-400">{card.label}</p>
            <p className="mt-1 text-sm font-semibold text-slate-100 break-words">{String(card.value)}</p>
            <p className="mt-1 text-[11px] text-slate-500">{card.hint}</p>
          </div>
        ))}
      </div>
      <div className="mt-3 rounded-xl border border-slate-800 bg-slate-950/60 p-3">
        {metrics ? (
          <p className="text-xs text-slate-300">
            Live CPU/RAM values are fetched from <code>/api/system/metrics</code> (read-only local system data via backend).
            Disk: {metrics.disk ? `${metrics.disk.used_gb}/${metrics.disk.total_gb} GB (${metrics.disk.percent}%) on ${metrics.disk.path}` : "N/A"}.
          </p>
        ) : (
          <p className="text-xs text-amber-200/90">
            Live metrics are unavailable. Start the backend and install dependencies (including <code>psutil</code>) to enable
            real CPU/RAM monitoring.{metricsError ? ` Last error: ${metricsError}` : ""}
          </p>
        )}
      </div>
    </div>
  );
}
