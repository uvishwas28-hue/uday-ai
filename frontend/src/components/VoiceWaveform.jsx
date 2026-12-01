import { motion } from "framer-motion";

const bars = Array.from({ length: 24 }, (_, i) => i);

export default function VoiceWaveform({ active = false, mode = "idle" }) {
  const label = mode === "listening" ? "Listening waveform" : mode === "speaking" ? "Response waveform" : "Idle waveform";
  return (
    <div className="rounded-2xl border border-cyan-400/20 bg-slate-950/40 p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-white">Voice Waveform</h3>
        <span className={`text-xs ${active ? "text-cyan-300" : "text-slate-400"}`}>{label}</span>
      </div>
      <div className="flex h-24 items-end gap-1 rounded-xl border border-slate-800 bg-slate-950/70 px-3 py-2">
        {bars.map((bar) => {
          const base = 10 + (bar % 5) * 6;
          const peak = active ? 30 + ((bar * 7) % 55) : base + 4;
          return (
            <motion.div
              key={bar}
              className="w-full rounded-t bg-gradient-to-t from-blue-500/60 to-cyan-300/80"
              animate={{ height: active ? [base, peak, base * 0.9, peak * 0.75, base] : [8, 10, 8] }}
              transition={{
                duration: active ? 0.9 + (bar % 4) * 0.12 : 2.4,
                repeat: Infinity,
                ease: "easeInOut",
                delay: bar * 0.02
              }}
              style={{ minHeight: 6 }}
            />
          );
        })}
      </div>
      <p className="mt-2 text-xs text-slate-400">
        Visual animation reflects UI state. Microphone speech-to-text (Phase 4) and text-to-speech voice output (Phase 5) are active in supported browsers.
      </p>
    </div>
  );
}
