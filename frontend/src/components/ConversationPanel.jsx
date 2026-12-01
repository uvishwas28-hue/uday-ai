import { useMemo, useState } from "react";

function formatTime(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  return d.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function messageBody(msg) {
  if (msg?.type === "assistant_message") {
    const parts = [msg.response_text || msg.message || ""];
    const proposal = msg.action_proposal;
    if (proposal?.preview?.title) {
      const confirm = proposal.requires_confirmation ? " (confirmation required)" : " (safe action; may auto-execute)";
      parts.push(`\nProposed action: ${proposal.preview.title}${confirm}`);
      if (proposal.preview.preview_text) parts.push(`Preview: ${proposal.preview.preview_text}`);
      if (proposal.error) parts.push(`Action issue: ${proposal.error}`);
    }
    if (msg.automation_result?.execution?.message) {
      parts.push(`\nResult: ${msg.automation_result.execution.message}`);
    }
    if (msg.intent && msg.response_type) {
      parts.push(`\n[Intent: ${msg.intent} | ${msg.response_type}]`);
    }
    return parts.filter(Boolean).join("\n");
  }
  if (msg?.type === "automation_result" || msg?.type === "automation_error" || msg?.type === "automation_preview") {
    return msg.message || msg.preview?.preview_text || msg.execution?.message || msg.error || JSON.stringify(msg);
  }
  return msg.text ?? msg.message ?? (msg.received ? JSON.stringify(msg.received) : JSON.stringify(msg));
}

export default function ConversationPanel({ messages, connected, onSend }) {
  const [draft, setDraft] = useState("");

  const visible = useMemo(() => messages.slice(-40), [messages]);

  function handleSubmit(e) {
    e.preventDefault();
    const text = draft.trim();
    if (!text) return;
    onSend(text);
    setDraft("");
  }

  return (
    <div className="flex h-full min-h-[360px] flex-col rounded-2xl border border-cyan-400/20 bg-slate-950/40 p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-white">Conversation Panel</h3>
        <span className={`text-xs ${connected ? "text-emerald-300" : "text-amber-300"}`}>
          {connected ? "Live WebSocket" : "Offline"}
        </span>
      </div>

      <div className="flex-1 space-y-2 overflow-auto rounded-xl border border-slate-800 bg-slate-950/70 p-3">
        {visible.length === 0 ? (
          <div className="text-sm text-slate-400">
            No messages yet. Connect the backend, then type or speak a command. Phase 9 enforces a security-hardened flow: AI understands
            English/Hindi/Hinglish, the backend validates inputs and prepares allowlisted previews only, safe no-confirm actions may auto-execute
            after preview, and sensitive actions require explicit token-based confirmation (reply "confirm"/"cancel" or "haan"/"nahi", or use the Automation panel).
          </div>
        ) : (
          visible.map((msg, idx) => {
            const isUser = msg.role === "user";
            const isAssistantAI = msg.type === "assistant_message";
            const label = isUser ? "You" : isAssistantAI ? "UDAY AI" : msg.type ? `UDAY - ${msg.type}` : "UDAY";
            const body = messageBody(msg);
            return (
              <div
                key={`${msg._receivedAt || msg.timestamp || idx}-${idx}`}
                className={`rounded-lg border px-3 py-2 text-sm ${
                  isUser
                    ? "border-cyan-400/20 bg-cyan-500/10 text-slate-100"
                    : isAssistantAI
                      ? "border-emerald-400/20 bg-emerald-500/10 text-slate-100"
                      : "border-slate-700/70 bg-slate-900/60 text-slate-200"
                }`}
              >
                <div className="mb-1 flex items-center justify-between gap-2 text-[11px] text-slate-400">
                  <span>{label}</span>
                  <span>{formatTime(msg._receivedAt || msg.timestamp)}</span>
                </div>
                <div className="whitespace-pre-wrap break-words">{String(body)}</div>
              </div>
            );
          })
        )}
      </div>

      <form onSubmit={handleSubmit} className="mt-3 flex gap-2">
        <input
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder={connected ? "Type or speak a command, or reply 'confirm'/'cancel'..." : "Connect backend to send messages..."}
          className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-slate-900/70 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:border-cyan-400/50 focus:outline-none"
        />
        <button
          type="submit"
          disabled={!connected || !draft.trim()}
          className="rounded-lg bg-cyan-500/20 px-4 py-2 text-sm font-medium text-cyan-100 ring-1 ring-cyan-400/30 transition hover:bg-cyan-500/30 disabled:cursor-not-allowed disabled:opacity-40"
        >
          Send
        </button>
      </form>
    </div>
  );
}
