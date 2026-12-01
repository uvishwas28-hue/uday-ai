import { motion } from "framer-motion";

export default function MicIndicator({
  listening,
  supported,
  statusText,
  error,
  interimTranscript,
  language,
  onLanguageChange,
  onToggle
}) {
  return (
    <div className="rounded-2xl border border-cyan-400/20 bg-slate-950/40 p-4">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-white">Microphone & Speech Recognition</h3>
          <p className="mt-1 text-xs text-slate-400">
            Real browser microphone capture and speech-to-text (Phase 4). Wake-word detection and command execution come in later phases.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <motion.span
            className={`h-3 w-3 rounded-full ${listening ? "bg-cyan-300" : "bg-slate-600"}`}
            animate={{ opacity: listening ? [0.4, 1, 0.4] : 1, scale: listening ? [1, 1.3, 1] : 1 }}
            transition={{ duration: 1, repeat: listening ? Infinity : 0 }}
          />
          <span className={`text-xs font-medium ${listening ? "text-cyan-300" : "text-slate-400"}`}>
            {listening ? "Listening" : "Idle"}
          </span>
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={onToggle}
          disabled={!supported}
          className={`rounded-lg px-4 py-2 text-sm font-medium transition ${
            listening
              ? "bg-cyan-500/20 text-cyan-100 ring-1 ring-cyan-400/40 hover:bg-cyan-500/30"
              : "bg-slate-800 text-slate-100 ring-1 ring-slate-700 hover:bg-slate-700"
          } disabled:cursor-not-allowed disabled:opacity-50`}
        >
          {listening ? "Stop Listening" : "Start Listening"}
        </button>

        <label className="flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-900/60 px-3 py-2 text-xs text-slate-300">
          <span>Language</span>
          <select
            value={language}
            onChange={(e) => onLanguageChange?.(e.target.value)}
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-slate-100 focus:border-cyan-400/50 focus:outline-none"
          >
            <option value="en-IN">English (India)</option>
            <option value="en-US">English (US)</option>
            <option value="hi-IN">Hindi (India)</option>
          </select>
        </label>

        <div className="rounded-lg border border-slate-800 bg-slate-900/60 px-3 py-2 text-xs text-slate-400">
          Wake word: <span className="text-slate-200">"Hey UDAY"</span> (planned)
        </div>
      </div>

      <div className="mt-3 space-y-2">
        <div className="rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2 text-xs text-slate-300">
          <span className="text-slate-400">Status:</span> {statusText || "Ready"}
        </div>
        {interimTranscript ? (
          <div className="rounded-lg border border-cyan-400/20 bg-cyan-500/5 px-3 py-2 text-xs text-cyan-100">
            <span className="text-cyan-300">Interim transcript:</span> {interimTranscript}
          </div>
        ) : null}
        {error ? (
          <div className="rounded-lg border border-rose-400/20 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
            {error}
          </div>
        ) : null}
        {!supported ? (
          <div className="rounded-lg border border-amber-400/20 bg-amber-500/10 px-3 py-2 text-xs text-amber-200">
            This browser does not support the Web Speech API. For Phase 4 microphone speech recognition, use Microsoft Edge or Google Chrome on Windows.
          </div>
        ) : null}
      </div>
    </div>
  );
}
