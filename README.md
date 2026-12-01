# UDAY AI – Advanced Personal Voice-Controlled Desktop Assistant (Windows)

UDAY AI is a **security-first, local Windows desktop assistant prototype** inspired by JARVIS-style interaction. It combines a **React (Vite + Tailwind + Framer Motion)** dashboard, a **FastAPI** backend, **WebSockets** for real-time communication, browser-based **speech-to-text / text-to-speech**, rule-based **EN/HI/Hinglish natural-language intent processing**, and **allowlisted Windows desktop automation** with previews, confirmations, emergency stop, and audit logging.

> **Security model:** UDAY AI never executes arbitrary AI-generated terminal commands. Only predefined, validated backend actions may run, and sensitive/destructive actions require explicit user confirmation and safety checks.

## Architecture

`React Frontend -> FastAPI Backend -> AI Processing -> Command Validation -> Windows Automation -> Voice Response`

- **Frontend:** `frontend/` (React + Vite, Tailwind CSS, Framer Motion, browser Web Speech APIs)
- **Backend:** `backend/` (FastAPI, Pydantic settings, WebSocket manager, AI intent processor, allowlisted automation service)
- **Real-time:** WebSocket endpoint `/ws` plus REST APIs under `/api/*`
- **Automation safety:** allowlist registry, parameter validation, preview-before-execute, token-based confirmation for sensitive actions, emergency stop, bounded audit log

## Phase-by-phase implementation status (Phases 1–10)

- **Phase 1 – Project setup & folder structure:** Monorepo-style layout with `frontend/`, `backend/`, root scripts, and environment/config files.
- **Phase 2 – React futuristic dashboard:** JARVIS-inspired UI (animated AI core, waveform, voice indicators, conversation panel, command status, system dashboard, dark theme).
- **Phase 3 – Python FastAPI backend:** REST health/status/metrics APIs, CORS, service structure, and WebSocket hub foundation.
- **Phase 4 – Microphone and speech recognition:** Browser Web Speech recognition hook/UI integration and transcript flow to backend/AI.
- **Phase 5 – Text-to-speech response:** Browser speech synthesis hook/voice selection and assistant response playback.
- **Phase 6 – Windows desktop automation:** Allowlisted automation actions (apps, browser/search, media keys, windows, screenshot, safe folder creation, lock/scheduled shutdown-restart/cancel) with preview/execute/status APIs.
- **Phase 7 – AI natural-language command processing:** Rule-based EN/HI/Hinglish intent parsing, context/history, clarifications, safe action proposals, and conversational confirmation handling.
- **Phase 8 – Frontend/backend connection:** End-to-end chat/voice + WebSocket/REST integration, automation panel wiring, live status/metrics, and real-time assistant flow.
- **Phase 9 – Security and permissions:** Input/WS validation and limits, stricter action parameter/path/URL validation, token-enforced confirmations for sensitive actions, emergency stop enforcement, source-tagged previews, bounded automation audit log and UI/API exposure.
- **Phase 10 – Testing and Windows application packaging:** Automated backend safety/API tests (no GUI side effects), packaged-frontend static serving from FastAPI, Windows run/build/test/package scripts, launcher for local packaged use, and PyInstaller packaging helper scripts.

## Key files

### Backend
- `backend/app/main.py` – FastAPI app, CORS, API router mount, WebSocket endpoint (`/ws`), packaged frontend serving (`frontend/dist`)
- `backend/app/api/routes.py` – REST endpoints (`/api/health`, `/api/status`, `/api/system/metrics`, `/api/ai/*`, `/api/automation/*`)
- `backend/app/core/config.py` – app settings, CORS origins, input/WS limits
- `backend/app/ai/intent_engine.py` – EN/HI/Hinglish intent/entity detection and safe action mapping
- `backend/app/ai/processor.py` – conversation context, clarifications, confirmation flow, action proposals
- `backend/app/automation/actions.py` – **allowlisted action registry**, validation, previews, fixed handlers (no arbitrary commands)
- `backend/app/automation/service.py` – preview/execute/confirm flow, emergency stop, pending confirmations, bounded audit log
- `backend/app/services/system_metrics.py` – read-only CPU/RAM/platform metrics
- `backend/app/services/websocket_manager.py` – WebSocket connection/event manager
- `backend/tests/test_phase10_core.py` – Phase 10 automated backend tests
- `backend/launch_uday_ai.py` – local packaged launcher (opens browser + runs backend)
- `backend/requirements.txt` – backend/runtime/test dependencies
- `backend/requirements-packaging.txt` – packaging dependencies (includes PyInstaller)

### Frontend
- `frontend/src/App.jsx` – main UI orchestration (chat, STT/TTS, WS/REST, AI, automation, audit/status)
- `frontend/src/hooks/useWebSocket.js` – auto-reconnecting WebSocket hook
- `frontend/src/hooks/useSpeechRecognition.js` – browser speech recognition hook
- `frontend/src/hooks/useTextToSpeech.js` – browser speech synthesis hook
- `frontend/src/components/AutomationPanel.jsx` – allowlisted actions, preview/confirm/execute, stop/resume, audit/status
- `frontend/src/components/ConversationPanel.jsx`, `VoiceControls.jsx`, `SystemDashboard.jsx`, `TopBar.jsx`, etc. – dashboard UI
- `frontend/package.json`, `frontend/vite.config.js` – frontend scripts/build config

### Root scripts (Windows)
- `start_dev_backend.cmd` – create/activate venv, install backend deps, run FastAPI dev server
- `start_dev_frontend.cmd` – install frontend deps (if needed), run Vite dev server
- `build_frontend.cmd` – build frontend production assets (`frontend/dist`)
- `run_tests.cmd` – run Phase 10 backend automated tests
- `start_uday_ai_packaged.cmd` – build frontend and run backend serving `frontend/dist` at `http://127.0.0.1:8000`
- `package_windows.cmd` / `package_windows.ps1` – best-effort PyInstaller packaging helpers

## Prerequisites

- **Operating System:** Windows 10/11 (automation features target Windows)
- **Python:** 3.10+ recommended (tested with Python 3.13 in this environment)
- **Node.js & npm:** Node 18+ recommended (Vite 5); npm available as `npm.cmd` on Windows PowerShell
- **Browser:** Microsoft Edge or Google Chrome recommended for Web Speech API (mic/TTS support varies by browser)
- **Hardware:** Microphone for voice input; speakers for TTS; GUI desktop session for Windows automation actions

## Install dependencies

### Backend (manual)
```powershell
cd D:\react.js\uday-ai\backend
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Frontend (manual)
```powershell
cd D:\react.js\uday-ai\frontend
npm.cmd install
```

> The provided root `.cmd` scripts can also create/install dependencies automatically for common local runs.

## How to run (development)

### Option A: Run backend and frontend separately (recommended for development)
1. **Start backend (Terminal 1):**
   ```powershell
   cd D:\react.js\uday-ai
   .\start_dev_backend.cmd
   ```
   Backend runs at: `http://127.0.0.1:8000` (API docs: `http://127.0.0.1:8000/docs`)

2. **Start frontend (Terminal 2):**
   ```powershell
   cd D:\react.js\uday-ai
   .\start_dev_frontend.cmd
   ```
   Vite dev UI runs at: `http://127.0.0.1:5173` (or another port if occupied)

3. Open the frontend URL in Chrome/Edge and allow microphone permission when prompted.

### Option B: Run packaged/local single-process mode (backend serves built frontend)
```powershell
cd D:\react.js\uday-ai
.\start_uday_ai_packaged.cmd
```
This builds `frontend/dist` (if needed) and starts FastAPI on `http://127.0.0.1:8000`, serving the UI from the backend.

## How to test

### 1) Automated backend tests (safe, no GUI side effects)
Runs intent parsing, action validation, automation security enforcement (token confirmations/emergency stop/audit), config limits, and API contract checks.

```powershell
cd D:\react.js\uday-ai
.\run_tests.cmd
```

Manual equivalent:
```powershell
cd D:\react.js\uday-ai\backend
.\.venv\Scripts\Activate.ps1  # if using venv
python -m unittest discover -s tests -p "test_phase10*.py" -v
```

### 2) Backend compile check
```powershell
cd D:\react.js\uday-ai\backend
py -3 -m py_compile app\core\config.py app\automation\actions.py app\automation\service.py app\ai\processor.py app\api\routes.py app\main.py
```

### 3) Frontend production build
```powershell
cd D:\react.js\uday-ai\frontend
npm.cmd run build
```

### 4) Manual end-to-end UI test (recommended)
1. Start backend + frontend (dev) or packaged mode.
2. Confirm dashboard shows backend connected and WebSocket connected.
3. Test typed commands in chat: `what time is it`, `open notepad`, `search google for react tutorials`.
4. Verify **preview** appears before execution and sensitive actions require explicit confirmation.
5. Click **Emergency Stop** and confirm new executions/confirms are blocked until resumed.
6. Check automation audit/status panel and `/api/automation/audit`.
7. Test microphone (STT) and TTS in a supported browser with mic permission granted.

### 5) Manual Windows automation verification (real desktop actions)
> Perform only when you are ready for the action to occur on your computer.

- Safe/read-only: `get current time`, list windows (if exposed in UI/API flow).
- Low-risk allowlisted: open Notepad/Calculator/Edge (if installed), volume keys.
- Confirmation-required: open URL/search, screenshot, create folder inside allowed user folders, minimize/switch window.
- High-risk (explicit confirmation, scheduled/cancellable where applicable): lock computer, scheduled shutdown/restart, cancel scheduled shutdown.

## Windows application packaging

### Supported local packaged run (no fake binary required)
- Build frontend and serve from backend: `start_uday_ai_packaged.cmd`
- Launcher script: `backend/launch_uday_ai.py` (runs backend and opens local browser)

### PyInstaller executable build helper (best effort)
Requires Python packaging environment and dependencies in `backend/requirements-packaging.txt`.

```powershell
cd D:\react.js\uday-ai
.\package_windows.cmd
```
or
```powershell
cd D:\react.js\uday-ai
.\package_windows.ps1
```

If successful, the executable is generated under `backend\dist\UDAY-AI\UDAY-AI.exe` (bundles `frontend/dist` as app data). If PyInstaller fails in a specific environment, use `start_uday_ai_packaged.cmd` as the working packaged runtime.

## Security controls (important)

- **No arbitrary command execution:** AI output never runs shell commands directly. Only backend allowlisted action IDs/handlers are executable.
- **Command validation:** parameters are normalized/validated (types, lengths, control chars, URL schemes/hosts, restricted folder paths, bounded delays).
- **Preview before execution:** actions are previewed with resolved details before running.
- **Explicit confirmation for sensitive actions:** confirmation-required actions use backend-issued confirmation tokens/flow (not just a UI checkbox bypass).
- **Emergency stop:** blocks new executions/confirmations and clears pending confirmations until resumed.
- **Auditability:** backend records bounded automation/security audit events (`/api/automation/audit`, WS status updates, UI panel).
- **Local scope:** designed for the local user machine; no secret/password harvesting features are implemented.
- **No file deletion automation:** destructive file operations are not provided as allowlisted actions.

## Supported voice command examples

- English: "Hey UDAY, open Chrome", "Open VS Code", "Search Google for React tutorials", "Take a screenshot", "What time is it?", "Lock my computer"
- Hindi: "समय बताओ", "क्रोम खोलो", "गूगल पर रिएक्ट ट्यूटोरियल खोजो"
- Hinglish: "UDAY volume badhao", "notepad kholo", "computer lock karo"

Actual execution depends on installed apps, Windows permissions, and explicit confirmations for sensitive actions.

## Troubleshooting

- **`npm` not recognized in PowerShell:** use `npm.cmd` (already used by provided scripts).
- **`npm error ENOENT ... package.json` when running in wrong folder:** run frontend commands from `D:\react.js\uday-ai\frontend` or use root scripts.
- **Backend not reachable / UI shows offline:** start backend on port `8000` (`start_dev_backend.cmd`) and check `http://127.0.0.1:8000/api/health`.
- **WebSocket disconnected:** ensure backend is running, no firewall/proxy blocking localhost, and refresh the UI.
- **Mic not working:** allow microphone permission in browser/site settings; Chrome/Edge recommended; HTTPS is not required for localhost in most cases but browser support varies.
- **No speech output:** browser TTS voices may load asynchronously; select a voice in UI or try Edge/Chrome.
- **Automation action fails:** app may not be installed (`chrome`, `code`), Windows focus/permissions may block UI automation, or the action may require confirmation/emergency stop may be active.
- **Folder creation denied:** only paths under your user folders (Home/Desktop/Documents/Downloads) are allowed by design.
- **Shutdown/restart scheduled:** use "Cancel Scheduled Shutdown/Restart" action (runs `shutdown /a`) or confirm carefully before scheduling.
- **PyInstaller build fails:** install packaging deps in the active venv and retry; if environment-specific issues remain, use `start_uday_ai_packaged.cmd` which is fully supported.

## Notes and future upgrades

- Wake-word detection and external/original LLM integration are intentionally not implemented in this phase and can be added as future modules behind the same validation/automation safety boundaries.
- Do not grant or add capabilities that bypass the allowlist, confirmation flow, or emergency stop.
