from datetime import datetime, timezone
import json
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.ai.processor import ai_processor
from app.api.routes import router as api_router
from app.automation.actions import ActionError
from app.automation.service import automation_service
from app.core.config import settings
from app.services.system_metrics import get_system_metrics
from app.services.websocket_manager import ConnectionManager


def get_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Backend API and WebSocket hub for UDAY AI.",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(api_router, prefix="/api")
    return application


app = get_app()
ws_manager = ConnectionManager()

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"
FRONTEND_INDEX = FRONTEND_DIST / "index.html"


def _frontend_available() -> bool:
    return FRONTEND_INDEX.exists()


@app.get("/api/info")
def api_info() -> dict:
    """Backend metadata endpoint (useful when frontend is served from root in packaged mode)."""
    return {
        "app": settings.app_name,
        "version": settings.app_version,
        "message": "UDAY AI backend is running.",
        "phase": 10,
        "frontend_served": _frontend_available(),
        "health_endpoint": "/api/health",
        "status_endpoint": "/api/status",
        "metrics_endpoint": "/api/system/metrics",
        "ai_endpoint": "/api/ai/process",
        "automation_endpoint": "/api/automation/actions",
        "websocket_endpoint": "/ws",
        "docs": "/docs",
    }


@app.get("/", include_in_schema=False)
def root():
    """Serve packaged frontend when available; otherwise return backend info."""
    if _frontend_available():
        return FileResponse(FRONTEND_INDEX)
    return JSONResponse(
        {
            "app": settings.app_name,
            "version": settings.app_version,
            "message": "UDAY AI backend is running.",
            "phase": 10,
            "frontend_served": False,
            "health_endpoint": "/api/health",
            "status_endpoint": "/api/status",
            "metrics_endpoint": "/api/system/metrics",
            "ai_endpoint": "/api/ai/process",
            "automation_endpoint": "/api/automation/actions",
            "websocket_endpoint": "/ws",
            "docs": "/docs",
        }
    )


def _normalize_payload(raw: dict) -> tuple[str, dict]:
    """Normalize incoming websocket payloads from UI or simple clients."""
    event_type = str(raw.get("type") or "").strip()

    # Compatibility with simple JSON clients sending {"message": "..."}
    if not event_type and isinstance(raw.get("message"), str):
        return "user_message", {"text": raw.get("message", "")}

    payload = raw.get("payload")
    if isinstance(payload, dict):
        return event_type, payload

    # Also accept flat payloads (e.g. {"type":"user_message","text":"..."})
    flat_payload = {k: v for k, v in raw.items() if k != "type"}
    return event_type, flat_payload


def _is_ws_origin_allowed(origin: str | None) -> bool:
    if not origin:
        return True  # local non-browser clients/tests
    allowed = set(settings.cors_origins)
    # In packaged mode frontend is served by backend, so same-origin WS is expected.
    allowed.update({"http://127.0.0.1:8000", "http://localhost:8000"})
    return origin in allowed


async def _send_automation_error(websocket: WebSocket, message: str, action_id: str | None = None, confirmation_id: str | None = None) -> None:
    await ws_manager.send_event(
        websocket,
        "automation_error",
        {
            "ok": False,
            "message": message,
            "action_id": action_id,
            "confirmation_id": confirmation_id,
        },
    )


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    origin = websocket.headers.get("origin")
    if not _is_ws_origin_allowed(origin):
        await websocket.close(code=1008)
        return

    await ws_manager.connect(websocket)
    await ws_manager.send_event(
        websocket,
        "assistant_message",
        {
            "text": "WebSocket connected. UDAY AI Phase 10 backend is ready.",
            "mode": "system",
        },
    )

    try:
        while True:
            raw_text = await websocket.receive_text()
            if len(raw_text) > settings.max_ws_message_chars:
                await _send_automation_error(websocket, "WebSocket message too large.")
                continue

            try:
                raw = json.loads(raw_text)
            except json.JSONDecodeError:
                await ws_manager.send_event(
                    websocket,
                    "error",
                    {
                        "message": "Invalid JSON payload.",
                        "expected": {
                            "example": {
                                "type": "user_message",
                                "payload": {"text": "Hello UDAY AI"},
                            }
                        },
                    },
                )
                continue

            if not isinstance(raw, dict):
                await ws_manager.send_event(websocket, "error", {"message": "Payload must be a JSON object."})
                continue

            event_type, payload = _normalize_payload(raw)

            if event_type == "ping":
                await ws_manager.send_event(websocket, "pong", {"message": "pong"})
                continue

            if event_type == "hello":
                await ws_manager.send_event(
                    websocket,
                    "status",
                    {
                        "connected_clients": ws_manager.connection_count,
                        "message": "Handshake acknowledged.",
                        "phase": 10,
                    },
                )
                continue

            if event_type == "user_message":
                text = str(payload.get("text", "")).strip()[: settings.max_user_text_chars]
                await ws_manager.send_event(websocket, "ack", {"received_type": event_type, "text": text})
                result = ai_processor.process_input(text, source="websocket", language=payload.get("language"))
                await ws_manager.send_event(websocket, "assistant_message", result)
                continue

            if event_type == "speech_transcript":
                text = str(payload.get("text", "")).strip()[: settings.max_user_text_chars]
                is_final = bool(payload.get("is_final", True))
                await ws_manager.send_event(
                    websocket,
                    "ack",
                    {"received_type": event_type, "text": text, "is_final": is_final},
                )

                if not text:
                    await ws_manager.send_event(
                        websocket,
                        "assistant_message",
                        ai_processor.process_input("", source="speech", language=payload.get("language")),
                    )
                    continue

                result = ai_processor.process_input(
                    text,
                    source="speech" if is_final else "speech_interim",
                    language=payload.get("language"),
                )
                await ws_manager.send_event(websocket, "assistant_message", result)
                continue

            # Automation events (validated, allowlisted only; UI should preview before execute)
            if event_type == "automation_list":
                await ws_manager.send_event(
                    websocket,
                    "automation_actions",
                    {"ok": True, "actions": automation_service.actions(), "automation": automation_service.status()},
                )
                continue

            if event_type == "automation_status":
                await ws_manager.send_event(
                    websocket,
                    "automation_status",
                    {"ok": True, "automation": automation_service.status(), "audit": automation_service.audit(20)},
                )
                continue

            if event_type == "automation_preview":
                action_id = str(payload.get("action_id", "")).strip()
                params = payload.get("params") or {}
                if not isinstance(params, dict):
                    await _send_automation_error(websocket, "params must be an object", action_id=action_id)
                    continue
                try:
                    result = automation_service.preview(action_id, params, source="websocket")
                    await ws_manager.send_event(websocket, "automation_preview", result)
                except ActionError as e:
                    await _send_automation_error(websocket, str(e), action_id=action_id)
                continue

            if event_type == "automation_execute":
                action_id = str(payload.get("action_id", "")).strip()
                params = payload.get("params") or {}
                confirmed = bool(payload.get("confirmed", False))
                if not isinstance(params, dict):
                    await _send_automation_error(websocket, "params must be an object", action_id=action_id)
                    continue
                try:
                    result = automation_service.execute(action_id, params, confirmed=confirmed, source="websocket")
                    await ws_manager.send_event(websocket, "automation_result", result)
                except ActionError as e:
                    await _send_automation_error(websocket, str(e), action_id=action_id)
                continue

            if event_type == "automation_confirm":
                confirmation_id = str(payload.get("confirmation_id", "")).strip()
                try:
                    result = automation_service.confirm(confirmation_id, source="websocket")
                    await ws_manager.send_event(websocket, "automation_result", result)
                except ActionError as e:
                    await _send_automation_error(websocket, str(e), confirmation_id=confirmation_id)
                continue

            if event_type == "automation_stop":
                reason = str(payload.get("reason") or "Emergency stop requested from UI").strip()[:300]
                result = automation_service.stop(reason=reason, source="websocket")
                await ws_manager.send_event(websocket, "automation_stop", {"ok": True, **result})
                continue

            if event_type == "automation_resume":
                result = automation_service.resume(source="websocket")
                await ws_manager.send_event(websocket, "automation_resume", {"ok": True, **result})
                continue

            await ws_manager.send_event(
                websocket,
                "error",
                {
                    "message": f"Unsupported event type: {event_type or '(missing)'}",
                    "supported_types": [
                        "ping",
                        "hello",
                        "user_message",
                        "speech_transcript",
                        "automation_list",
                        "automation_status",
                        "automation_preview",
                        "automation_execute",
                        "automation_confirm",
                        "automation_stop",
                        "automation_resume",
                    ],
                },
            )
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


# Serve frontend static assets when a production build exists (Phase 10 packaging/runtime)
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        # Never shadow API, websocket, or docs routes
        if full_path.startswith("api/") or full_path.startswith("ws") or full_path.startswith("docs") or full_path.startswith("redoc") or full_path == "openapi.json":
            return JSONResponse({"detail": "Not Found"}, status_code=404)
        candidate = (FRONTEND_DIST / full_path).resolve()
        try:
            candidate.relative_to(FRONTEND_DIST.resolve())
        except Exception:
            candidate = None
        if candidate and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_INDEX)
