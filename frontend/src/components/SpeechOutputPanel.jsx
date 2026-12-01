export default function SpeechOutputPanel({
  supported,
  enabled,
  onEnabledChange,
  speaking,
  error,
  voices,
  selectedVoiceURI,
  onVoiceChange,
  rate,
  onRateChange,
  onTest,
  onStop
}) {
  return (
    <div className="rounded-2xl border border-cyan-400/20 bg-slate-950/40 p-4">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h3 className="text-sm font-semibold text-white">Voice Response (TTS)</h3>
        <span className={`text-xs ${speaking ? "text-cyan-300" : enabled ? "text-emerald-300" : "text-slate-400"}`}>
          {speaking ? "Speaking" : enabled ? "Auto-speak on" : "Auto-speak off"}
        </span>
      </div>

      <p className="text-xs text-slate-400">
        Real text-to-speech output using browser voices (Phase 5). Responses are spoken for supported events/messages.
      </p>

      {!supported ? (
        <div className="mt-3 rounded-lg border border-amber-400/20 bg-amber-500/10 px-3 py-2 text-xs text-amber-200">
          Text-to-speech is not supported in this browser. Use Microsoft Edge or Google Chrome on Windows.
        </div>
      ) : (
        <div className="mt-3 space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <label className="flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-900/60 px-3 py-2 text-xs text-slate-200">
              <input
                type="checkbox"
                checked={enabled}
                onChange={(e) => onEnabledChange?.(e.target.checked)}
                className="accent-cyan-400"
              />
              Auto-speak assistant responses
            </label>
            <button
              type="button"
              onClick={onTest}
              className="rounded-lg bg-slate-800 px-3 py-2 text-xs font-medium text-slate-100 ring-1 ring-slate-700 hover:bg-slate-700"
            >
              Test Voice
            </button>
            <button
              type="button"
              onClick={onStop}
              disabled={!speaking}
              className="rounded-lg bg-cyan-500/20 px-3 py-2 text-xs font-medium text-cyan-100 ring-1 ring-cyan-400/30 hover:bg-cyan-500/30 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Stop Speaking
            </button>
          </div>

          <div className="grid gap-2 sm:grid-cols-2">
            <label className="flex flex-col gap-1 rounded-lg border border-slate-800 bg-slate-900/60 px-3 py-2 text-xs text-slate-300">
              <span>Voice</span>
              <select
                value={selectedVoiceURI}
                onChange={(e) => onVoiceChange?.(e.target.value)}
                className="rounded border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-slate-100 focus:border-cyan-400/50 focus:outline-none"
              >
                <option value="">System default</option>
                {voices.map((v) => (
                  <option key={v.voiceURI} value={v.voiceURI}>
                    {v.label}
                  </option>
                ))}
              </select>
            </label>

            <label className="flex flex-col gap-1 rounded-lg border border-slate-800 bg-slate-900/60 px-3 py-2 text-xs text-slate-300">
              <span>Rate: {Number(rate).toFixed(1)}x</span>
              <input
                type="range"
                min="0.7"
                max="1.4"
                step="0.1"
                value={rate}
                onChange={(e) => onRateChange?.(Number(e.target.value))}
                className="accent-cyan-400"
              />
            </label>
          </div>

          {error ? (
            <div className="rounded-lg border border-rose-400/20 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
              {error}
            </div>
          ) : null}
        </div>
      )}
    </div>
  );
}
