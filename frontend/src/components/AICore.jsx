import { motion } from "framer-motion";

export default function AICore({ listening = false, speaking = false, connected = false }) {
  const modeLabel = speaking ? "Responding" : listening ? "Listening" : connected ? "Online" : "Offline";
  const pulseColor = speaking ? "rgba(59,130,246,0.35)" : listening ? "rgba(34,211,238,0.4)" : "rgba(34,211,238,0.2)";

  return (
    <div className="relative flex h-[320px] w-full items-center justify-center overflow-hidden rounded-2xl border border-cyan-400/20 bg-slate-950/40">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_center,rgba(34,211,238,0.12),transparent_55%)]" />
      <div className="pointer-events-none absolute inset-0 opacity-30" style={{
        backgroundImage: "linear-gradient(rgba(34,211,238,0.08) 1px, transparent 1px), linear-gradient(90deg, rgba(34,211,238,0.08) 1px, transparent 1px)",
        backgroundSize: "28px 28px"
      }} />

      <div className="relative flex h-72 w-72 items-center justify-center">
        <motion.div
          className="absolute h-72 w-72 rounded-full border border-cyan-400/20"
          animate={{ rotate: 360 }}
          transition={{ duration: 22, repeat: Infinity, ease: "linear" }}
        />
        <motion.div
          className="absolute h-56 w-56 rounded-full border border-blue-400/30 border-dashed"
          animate={{ rotate: -360 }}
          transition={{ duration: 16, repeat: Infinity, ease: "linear" }}
        />
        <motion.div
          className="absolute h-44 w-44 rounded-full border border-cyan-300/30"
          animate={{ scale: [1, 1.03, 1], opacity: [0.6, 0.9, 0.6] }}
          transition={{ duration: 2.8, repeat: Infinity, ease: "easeInOut" }}
        />
        <motion.div
          className="absolute h-32 w-32 rounded-full"
          style={{ background: pulseColor, boxShadow: `0 0 40px ${pulseColor}` }}
          animate={{ scale: listening || speaking ? [1, 1.18, 1] : [1, 1.08, 1], opacity: [0.7, 1, 0.7] }}
          transition={{ duration: listening || speaking ? 1.1 : 2.4, repeat: Infinity, ease: "easeInOut" }}
        />
        <motion.div
          className="absolute h-20 w-20 rounded-full border border-cyan-200/60 bg-slate-900/70 backdrop-blur"
          animate={{ rotate: 360 }}
          transition={{ duration: 8, repeat: Infinity, ease: "linear" }}
        />
        <div className="relative z-10 text-center">
          <div className="text-[10px] uppercase tracking-[0.35em] text-cyan-200/90">UDAY CORE</div>
          <div className="mt-1 text-2xl font-semibold text-white">AI</div>
          <div className={`mt-1 text-xs ${connected ? "text-cyan-300" : "text-amber-300"}`}>{modeLabel}</div>
        </div>
      </div>

      <div className="absolute bottom-3 left-3 right-3 flex items-center justify-between text-[11px] text-slate-400">
        <span>Holographic Interface · Phase 2 UI</span>
        <span className={connected ? "text-emerald-300" : "text-amber-300"}>
          {connected ? "Backend linked" : "Backend not linked"}
        </span>
      </div>
    </div>
  );
}
