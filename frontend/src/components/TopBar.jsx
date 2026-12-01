import { useEffect, useState } from "react";
import { formatDateTime } from "../utils/time";

export default function TopBar({ appName = "UDAY AI", phase = "Phase 2 / 10", wsStatus = "disconnected" }) {
  const [now, setNow] = useState(() => new Date());

  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(id);
  }, []);

  const { datePart, timePart } = formatDateTime(now);
  const wsColor =
    wsStatus === "connected"
      ? "text-emerald-300 border-emerald-400/30 bg-emerald-500/10"
      : wsStatus === "connecting"
        ? "text-cyan-300 border-cyan-400/30 bg-cyan-500/10"
        : wsStatus === "error"
          ? "text-rose-300 border-rose-400/30 bg-rose-500/10"
          : "text-amber-300 border-amber-400/30 bg-amber-500/10";

  return (
    <header className="rounded-2xl border border-cyan-400/20 bg-slate-950/40 p-4 md:p-5">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <p className="text-xs uppercase tracking-[0.3em] text-cyan-300/80">Advanced Personal Voice-Controlled Desktop Assistant</p>
          <h1 className="mt-1 text-3xl font-bold text-white md:text-4xl">{appName}</h1>
          <p className="mt-2 text-sm text-slate-300">
            Futuristic dashboard interface (Phase 2). Voice, AI command execution, and Windows automation will be integrated in upcoming phases.
          </p>
        </div>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-3 lg:min-w-[420px]">
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 px-3 py-2">
            <p className="text-[11px] uppercase tracking-wide text-slate-400">Date</p>
            <p className="mt-1 text-sm font-medium text-slate-100">{datePart}</p>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 px-3 py-2">
            <p className="text-[11px] uppercase tracking-wide text-slate-400">Time</p>
            <p className="mt-1 text-sm font-medium text-slate-100 tabular-nums">{timePart}</p>
          </div>
          <div className={`rounded-xl border px-3 py-2 ${wsColor}`}>
            <p className="text-[11px] uppercase tracking-wide opacity-80">Backend</p>
            <p className="mt-1 text-sm font-medium capitalize">{wsStatus}</p>
            <p className="text-[11px] opacity-80">{phase}</p>
          </div>
        </div>
      </div>
    </header>
  );
}
