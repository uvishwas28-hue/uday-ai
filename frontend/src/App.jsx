import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import AICore from "./components/AICore";
import CommandStatusPanel from "./components/CommandStatusPanel";
import ConversationPanel from "./components/ConversationPanel";
import MicIndicator from "./components/MicIndicator";
import SpeechOutputPanel from "./components/SpeechOutputPanel";
import SystemMonitor from "./components/SystemMonitor";
import TopBar from "./components/TopBar";
import VoiceWaveform from "./components/VoiceWaveform";
import AutomationPanel from "./components/AutomationPanel";
import { useSpeechRecognition } from "./hooks/useSpeechRecognition";
import { useWebSocket } from "./hooks/useWebSocket";
import { useTextToSpeech } from "./hooks/useTextToSpeech";

function detectRuntimeOrigin() {
  if (typeof window === "undefined") {
    return { apiBase: "http://127.0.0.1:8000", wsUrl: "ws://127.0.0.1:8000/ws" };
  }
  const { protocol, hostname, port, origin } = window.location;
  const isViteDev = port === "5173" || port === "5174";
  if (isViteDev) {
    return { apiBase: "http://127.0.0.1:8000", wsUrl: "ws://127.0.0.1:8000/ws" };
  }
  const wsProto = protocol === "https:" ? "wss:" : "ws:";
  return { apiBase: origin, wsUrl: `${wsProto}//${hostname}${port ? `:${port}` : ""}/ws` };
}

const { apiBase: API_BASE, wsUrl: WS_URL } = detectRuntimeOrigin();

const initialMessages = [
  {
    role: "assistant",
    type: "system",
    text:
      "Namaste! I am UDAY AI. Phase 10 is active: security-hardened allowlisted automation, testing assets, and Windows packaging/runtime support are integrated. I can understand English, Hindi, and Hinglish, prepare validated previews, ask for confirmation before sensitive actions, and speak responses.",
    timestamp: new Date().toISOString(),
    _receivedAt: new Date().toISOString(),
  },
];

const initialStatuses = [
  {
    id: "phase10-ready",
    title: "Phase 10 security, testing and packaging active",
    detail:
      "Allowlisted automation with previews, token confirmations, emergency stop, audit logs, input validation, backend tests, and packaged frontend serving are available.",
    status: "completed",
    time: new Date().toLocaleTimeString("en-IN"),
  },
];

function formatEventTime(ts) {
  const d = ts ? new Date(ts) : new Date();
  return Number.isNaN(d.getTime()) ? new Date().toLocaleTimeString("en-IN") : d.toLocaleTimeString("en-IN");
}

function App() {
  const [messages, setMessages] = useState(initialMessages);
  const [statusEvents, setStatusEvents] = useState(initialStatuses);
  const [backendInfo, setBackendInfo] = useState(null);
  const [backendError, setBackendError] = useState("");
  const [metrics, setMetrics] = useState(null);
  const [metricsError, setMetricsError] = useState("");
  const [sttLanguage, setSttLanguage] = useState("en-IN");
  const [ttsEnabled, setTtsEnabled] = useState(true);
  const [ttsRate, setTtsRate] = useState(1.0);
  const [aiBusy, setAiBusy] = useState(false);
  const [aiMeta, setAiMeta] = useState(null);
  const [automationActions, setAutomationActions] = useState([]);
  const [automationStatus, setAutomationStatus] = useState({ emergency_stop: false, pending_confirmations: 0, recent_history: [], recent_audit: [] });
  const [pendingAction, setPendingAction] = useState(null);
  const [lastAutomationResult, setLastAutomationResult] = useState(null);
  const [automationBusy, setAutomationBusy] = useState(false);

  const wsCursorRef = useRef(0);
  const seenWsRef = useRef(new Set());
  const lastSpokenRef = useRef("");
  const lastHandledTranscriptRef = useRef("");

  const { status: wsStatus, messages: wsMessages, sendJson } = useWebSocket(WS_URL);

  const speech = useSpeechRecognition();
  const tts = useTextToSpeech();

  const connected = wsStatus === "connected";
  const listening = speech.isListening;
  const speaking = tts.isSpeaking;

  const pushStatus = useCallback((title, detail, status = "running") => {
    setStatusEvents((prev) => [
      {
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        title,
        detail,
        status,
        time: new Date().toLocaleTimeString("en-IN"),
      },
      ...prev,
    ].slice(0, 30));
  }, []);

  const pushMessage = useCallback((msg) => {
    setMessages((prev) => [
      ...prev,
      {
        ...msg,
        timestamp: msg.timestamp || new Date().toISOString(),
        _receivedAt: msg._receivedAt || new Date().toISOString(),
      },
    ].slice(-120));
  }, []);

  const apiGet = useCallback(async (path) => {
    const res = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data?.detail || data?.message || `HTTP ${res.status}`);
    return data;
  }, []);

  const apiPost = useCallback(async (path, body) => {
    const res = await fetch(`${API_BASE}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body || {}),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data?.detail || data?.message || `HTTP ${res.status}`);
    return data;
  }, []);

  const fetchBackendInfo = useCallback(async () => {
    try {
      const data = await apiGet("/api/status");
      setBackendInfo(data);
      setBackendError("");
      return data;
    } catch (e) {
      setBackendError(e.message || "Backend unavailable");
      return null;
    }
  }, [apiGet]);

  const fetchMetrics = useCallback(async () => {
    try {
      const data = await apiGet("/api/system/metrics");
      setMetrics(data.metrics || data);
      setMetricsError("");
    } catch (e) {
      setMetrics(null);
      setMetricsError(e.message || "Metrics unavailable");
    }
  }, [apiGet]);

  const fetchAutomationState = useCallback(async () => {
    try {
      const [actionsRes, statusRes, auditRes] = await Promise.all([
        apiGet("/api/automation/actions"),
        apiGet("/api/automation/status"),
        apiGet("/api/automation/audit?limit=20"),
      ]);
      setAutomationActions(actionsRes.actions || []);
      setAutomationStatus({
        ...(statusRes.automation || {}),
        recent_audit: auditRes.audit || (statusRes.automation || {}).recent_audit || [],
      });
    } catch {
      // ignore when backend offline
    }
  }, [apiGet]);

  useEffect(() => {
    fetchBackendInfo();
    fetchMetrics();
    fetchAutomationState();
    const id = window.setInterval(() => {
      fetchBackendInfo();
      fetchMetrics();
      fetchAutomationState();
    }, 10000);
    return () => window.clearInterval(id);
  }, [fetchBackendInfo, fetchMetrics, fetchAutomationState]);

  useEffect(() => {
    pushStatus("WebSocket status", `Current status: ${wsStatus}`, wsStatus === "connected" ? "completed" : wsStatus === "error" ? "failed" : "running");
  }, [wsStatus, pushStatus]);

  const speakText = useCallback((text) => {
    if (!ttsEnabled || !tts.isSupported) return;
    const clean = String(text || "").trim();
    if (!clean) return;
    if (lastSpokenRef.current === clean) return;
    lastSpokenRef.current = clean;
    tts.speak(clean, { rate: ttsRate });
  }, [ttsEnabled, tts, ttsRate]);

  const handleAssistantPayload = useCallback((payload, { speak = true } = {}) => {
    if (!payload) return;
    const msg = { ...payload, role: "assistant", type: "assistant_message" };
    pushMessage(msg);
    setAiMeta({
      intent: payload.intent,
      confidence: payload.confidence,
      response_type: payload.response_type,
      source: payload.source,
    });

    const proposal = payload.action_proposal;
    if (proposal && proposal.action_id && !proposal.executed && !proposal.cancelled && !proposal.error) {
      setPendingAction({
        action_id: proposal.action_id,
        title: proposal.title || proposal.action_id,
        params: proposal.params || {},
        requires_confirmation: !!proposal.requires_confirmation,
        confirmation_id: proposal.confirmation_id || null,
        confirmation_expires_at: proposal.confirmation_expires_at || null,
        risk: proposal.risk || "medium",
        preview: proposal.preview || {},
        summary: proposal.summary || proposal.title || proposal.action_id,
        source: payload.source || "ai",
      });
      pushStatus(
        proposal.requires_confirmation ? "Action requires confirmation" : "Safe action preview ready",
        proposal.summary || proposal.title || proposal.action_id,
        "pending"
      );
    } else if (proposal?.executed) {
      setLastAutomationResult(proposal.execution || proposal);
      setPendingAction(null);
      fetchAutomationState();
      pushStatus("Action executed", proposal.execution?.title || "Automation action completed", "completed");
    } else if (proposal?.cancelled) {
      setPendingAction(null);
      pushStatus("Action cancelled", "No system action was executed.", "completed");
    } else if (proposal?.error) {
      pushStatus("Action proposal blocked", proposal.error, "failed");
    }

    if (speak && payload.response_text) speakText(payload.response_text);
    setAiBusy(false);
  }, [pushMessage, pushStatus, fetchAutomationState, speakText]);

  const processAssistantPayload = useCallback((payload) => handleAssistantPayload(payload, { speak: true }), [handleAssistantPayload]);

  // WebSocket inbox processing
  useEffect(() => {
    if (wsCursorRef.current > wsMessages.length) wsCursorRef.current = 0;
    const incoming = wsMessages.slice(wsCursorRef.current);
    wsCursorRef.current = wsMessages.length;
    for (const evt of incoming) {
      const key = `${evt.type}|${evt.timestamp || ""}|${JSON.stringify(evt.payload || {}).slice(0, 180)}`;
      if (seenWsRef.current.has(key)) continue;
      seenWsRef.current.add(key);
      if (seenWsRef.current.size > 300) {
        const first = seenWsRef.current.values().next().value;
        seenWsRef.current.delete(first);
      }

      const payload = evt.payload || {};
      if (evt.type === "assistant_message") {
        processAssistantPayload(payload);
        continue;
      }
      if (evt.type === "automation_preview") {
        const preview = payload.preview || {};
        setPendingAction({
          action_id: preview.action_id,
          title: preview.title || preview.action_id,
          params: preview.params || {},
          requires_confirmation: !!payload.requires_confirmation,
          confirmation_id: payload.confirmation_id || null,
          confirmation_expires_at: payload.confirmation_expires_at || null,
          risk: preview.risk || "medium",
          preview: preview.preview || {},
          summary: preview.summary || preview.title,
          source: "websocket",
        });
        fetchAutomationState();
        pushStatus("Automation preview ready", preview.summary || preview.title || "Preview generated", "completed");
        continue;
      }
      if (evt.type === "automation_result") {
        setLastAutomationResult(payload.execution || payload);
        setPendingAction(null);
        pushMessage({ ...payload, role: "assistant", type: "automation_result" });
        fetchAutomationState();
        pushStatus("Automation executed", payload.execution?.title || "Action completed", "completed");
        continue;
      }
      if (evt.type === "automation_error" || evt.type === "error") {
        pushStatus("Automation/System notice", payload.message || "An error occurred", "failed");
        if (evt.type === "automation_error") fetchAutomationState();
        continue;
      }
      if (["automation_stop", "automation_resume", "automation_status", "automation_actions", "status", "ack", "pong"].includes(evt.type)) {
        if (evt.type === "status" || evt.type === "automation_status") fetchAutomationState();
      }
    }
  }, [wsMessages, processAssistantPayload, pushStatus, pushMessage, fetchAutomationState]);

  const sendUserText = useCallback(async (text, source = "text") => {
    const cleaned = String(text || "").trim();
    if (!cleaned) return;
    pushMessage({ role: "user", type: "user_message", text: cleaned, source });
    setAiBusy(true);
    pushStatus("Processing command", cleaned.slice(0, 120), "running");

    if (connected) {
      sendJson({ type: source === "speech" ? "speech_transcript" : "user_message", payload: { text: cleaned, source, language: sttLanguage, is_final: true } });
      return;
    }

    try {
      const data = await apiPost("/api/ai/process", { text: cleaned, source, language: sttLanguage });
      handleAssistantPayload(data, { speak: true });
    } catch (e) {
      setAiBusy(false);
      const msg = `AI request failed: ${e.message}`;
      pushMessage({ role: "assistant", type: "assistant_message", response_text: msg, text: msg, response_type: "error" });
      pushStatus("AI request failed", e.message, "failed");
      speakText("I could not process that request right now.");
    }
  }, [connected, sendJson, sttLanguage, apiPost, handleAssistantPayload, pushMessage, pushStatus, speakText]);

  // Final transcript handling
  useEffect(() => {
    const text = (speech.transcript || "").trim();
    if (!text) return;
    if (text === lastHandledTranscriptRef.current) return;
    lastHandledTranscriptRef.current = text;
    sendUserText(text, "speech");
    speech.resetTranscript();
  }, [speech.transcript, speech, sendUserText]);

  const handleMicToggle = useCallback(() => {
    if (speech.isListening) {
      speech.stopListening();
      pushStatus("Listening stopped", "Speech recognition paused.", "completed");
    } else {
      tts.stop();
      speech.startListening({ lang: sttLanguage });
      pushStatus("Listening started", `Microphone active (${sttLanguage}).`, "running");
    }
  }, [speech, sttLanguage, tts, pushStatus]);

  const handlePreview = useCallback(async (actionId, params) => {
    setAutomationBusy(true);
    try {
      const data = await apiPost("/api/automation/preview", { action_id: actionId, params });
      const preview = data.preview || {};
      setPendingAction({
        action_id: preview.action_id,
        title: preview.title || actionId,
        params: preview.params || params || {},
        requires_confirmation: !!data.requires_confirmation,
        confirmation_id: data.confirmation_id || null,
        confirmation_expires_at: data.confirmation_expires_at || null,
        risk: preview.risk || "medium",
        preview: preview.preview || {},
        summary: preview.summary || preview.title,
        source: "manual",
      });
      pushStatus("Preview generated", preview.summary || preview.title || actionId, "completed");
      await fetchAutomationState();
      return data;
    } catch (e) {
      pushStatus("Preview failed", e.message, "failed");
      throw e;
    } finally {
      setAutomationBusy(false);
    }
  }, [apiPost, pushStatus, fetchAutomationState]);

  const handleExecute = useCallback(async (actionId, params) => {
    setAutomationBusy(true);
    try {
      const data = await apiPost("/api/automation/execute", { action_id: actionId, params, confirmed: false });
      setLastAutomationResult(data.execution || data);
      pushStatus("Automation executed", data.execution?.title || actionId, "completed");
      await fetchAutomationState();
      return data;
    } catch (e) {
      pushStatus("Execution blocked/failed", e.message, "failed");
      throw e;
    } finally {
      setAutomationBusy(false);
    }
  }, [apiPost, pushStatus, fetchAutomationState]);

  const handleConfirm = useCallback(async (confirmationId) => {
    if (!confirmationId) return;
    setAutomationBusy(true);
    try {
      const data = await apiPost("/api/automation/confirm", { confirmation_id: confirmationId });
      setLastAutomationResult(data.execution || data);
      setPendingAction(null);
      pushStatus("Confirmed action executed", data.execution?.title || "Action completed", "completed");
      await fetchAutomationState();
      return data;
    } catch (e) {
      pushStatus("Confirmation failed", e.message, "failed");
      await fetchAutomationState();
      throw e;
    } finally {
      setAutomationBusy(false);
    }
  }, [apiPost, pushStatus, fetchAutomationState]);

  const handleStop = useCallback(async () => {
    setAutomationBusy(true);
    try {
      const data = await apiPost("/api/automation/stop", {});
      setPendingAction(null);
      pushStatus("Emergency stop activated", data.message || "Automation stopped and pending confirmations cleared.", "blocked");
      await fetchAutomationState();
    } catch (e) {
      pushStatus("Emergency stop failed", e.message, "failed");
    } finally {
      setAutomationBusy(false);
    }
  }, [apiPost, pushStatus, fetchAutomationState]);

  const handleResume = useCallback(async () => {
    setAutomationBusy(true);
    try {
      const data = await apiPost("/api/automation/resume", {});
      pushStatus("Automation resumed", data.message || "Execution resumed.", "completed");
      await fetchAutomationState();
    } catch (e) {
      pushStatus("Resume failed", e.message, "failed");
    } finally {
      setAutomationBusy(false);
    }
  }, [apiPost, pushStatus, fetchAutomationState]);

  const waveformMode = speaking ? "speaking" : listening ? "listening" : "idle";
  const waveformActive = speaking || listening || aiBusy;

  const combinedStatus = useMemo(() => statusEvents, [statusEvents]);

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100">
      <div className="cyber-grid absolute inset-0 opacity-50" aria-hidden="true" />
      <div className="relative z-10 mx-auto flex max-w-7xl flex-col gap-4 p-4 md:p-6">
        <TopBar appName="UDAY AI" phase="Phase 10 / 10" wsStatus={wsStatus} />

        <div className="grid gap-4 lg:grid-cols-[1.15fr_1fr]">
          <section className="space-y-4">
            <AICore listening={listening} speaking={speaking} connected={connected} />
            <VoiceWaveform active={waveformActive} mode={waveformMode} />
            <MicIndicator
              listening={listening}
              supported={speech.isSupported}
              statusText={listening ? "Listening..." : (speech.error || "Ready")}
              error={speech.error}
              interimTranscript={speech.interimTranscript}
              language={sttLanguage}
              onLanguageChange={setSttLanguage}
              onToggle={handleMicToggle}
            />
            <SpeechOutputPanel
              supported={tts.isSupported}
              enabled={ttsEnabled}
              onEnabledChange={setTtsEnabled}
              speaking={tts.isSpeaking}
              error={tts.error}
              voices={tts.voices}
              selectedVoiceURI={tts.selectedVoiceURI}
              onVoiceChange={tts.setSelectedVoiceURI}
              rate={ttsRate}
              onRateChange={setTtsRate}
              onTest={() => speakText("Hello, I am UDAY AI. Phase 10 testing and packaging systems are ready.")}
              onStop={tts.stop}
            />
          </section>

          <section className="space-y-4">
            <SystemMonitor wsStatus={wsStatus} metrics={metrics} metricsError={metricsError || backendError} />
            <CommandStatusPanel events={combinedStatus} />
            <div className="rounded-2xl border border-cyan-400/20 bg-slate-950/40 p-4 text-xs text-slate-300 space-y-2">
              <div><span className="text-slate-400">Backend:</span> {backendInfo ? `${backendInfo.app} v${backendInfo.version}` : (backendError || "Not connected")}</div>
              <div><span className="text-slate-400">AI:</span> {aiBusy ? "Processing..." : (aiMeta?.intent ? `${aiMeta.intent} (${aiMeta.response_type || "response"})` : "Ready")}</div>
              <div><span className="text-slate-400">Emergency stop:</span> {automationStatus.emergency_stop ? "ON (executions blocked)" : "OFF"}</div>
              <div><span className="text-slate-400">Runtime mode:</span> {window.location.port === "5173" || window.location.port === "5174" ? "Vite dev (frontend) + FastAPI backend" : "Packaged/same-origin backend-served UI"}</div>
            </div>
          </section>
        </div>

        <div className="grid gap-4 lg:grid-cols-[1.1fr_1fr]">
          <ConversationPanel messages={messages} connected={connected} onSend={(text) => sendUserText(text, "text")} />
          <AutomationPanel
            actions={automationActions}
            automationStatus={automationStatus}
            pendingAction={pendingAction}
            lastResult={lastAutomationResult}
            busy={automationBusy}
            onRefresh={fetchAutomationState}
            onPreview={handlePreview}
            onExecute={handleExecute}
            onConfirm={handleConfirm}
            onStop={handleStop}
            onResume={handleResume}
            onClearPending={() => setPendingAction(null)}
          />
        </div>

        <section className="rounded-2xl border border-cyan-400/20 bg-slate-950/40 p-4">
          <h3 className="text-sm font-semibold text-white">Phase 10 Complete: Security, Testing &amp; Windows Packaging</h3>
          <ul className="mt-2 grid gap-1 text-xs text-slate-300 md:grid-cols-2">
            <li>• Hardened allowlisted automation, previews, token confirmations, emergency stop, and audit trail.</li>
            <li>• Backend/WS input validation, origin checks, and safe error handling for real-time use.</li>
            <li>• Automated backend tests for intents, validation/security enforcement, and API contracts (no GUI side effects).</li>
            <li>• Windows scripts for dev/build/test/packaged run and FastAPI serving of `frontend/dist` for single-process local mode.</li>
          </ul>
        </section>
      </div>
    </main>
  );
}

export default App;
