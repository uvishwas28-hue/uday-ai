from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Body, HTTPException

from app.ai.processor import ai_processor
from app.automation.actions import ActionError
from app.automation.service import automation_service
from app.core.config import settings
from app.services.system_metrics import get_system_metrics

router = APIRouter()


@router.get("/health")
def health_check() -> dict:
    """Health endpoint for setup and runtime verification."""
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "phase": 10,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/status")
def backend_status() -> dict:
    """Backend capability/status summary for dashboard integration."""
    return {
        "app": settings.app_name,
        "version": settings.app_version,
        "phase": 10,
        "environment": settings.environment,
        "phases_completed": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        "current_phase": 10,
        "capabilities": {
            "health_check": True,
            "system_metrics": True,
            "websocket": True,
            "speech_to_text": True,
            "text_to_speech": True,
            "ai_command_processing": True,
            "windows_automation": True,
            "command_validation_enforcement": True,
            "emergency_stop": True,
            "security_permissions_hardening": True,
            "automation_audit_log": True,
            "input_validation_limits": True,
            "testing_suite": True,
            "windows_packaging_scripts": True,
            "frontend_static_serving": True,
        },
        "endpoints": {
            "root": "/",
            "health": "/api/health",
            "status": "/api/status",
            "system_metrics": "/api/system/metrics",
            "ai_process": "/api/ai/process",
            "ai_context": "/api/ai/context",
            "automation_actions": "/api/automation/actions",
            "automation_preview": "/api/automation/preview",
            "automation_execute": "/api/automation/execute",
            "automation_confirm": "/api/automation/confirm",
            "automation_stop": "/api/automation/stop",
            "automation_resume": "/api/automation/resume",
            "automation_status": "/api/automation/status",
            "automation_audit": "/api/automation/audit",
            "websocket": "/ws",
            "docs": "/docs",
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/system/metrics")
def system_metrics() -> dict:
    """Read-only local CPU/RAM/platform metrics for the dashboard."""
    return {
        "status": "ok",
        "phase": 10,
        "metrics": get_system_metrics(),
    }


@router.post("/ai/process")
def ai_process(payload: dict[str, Any] = Body(default_factory=dict)) -> dict:
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Invalid request payload.")
    text = str(payload.get("text", "")).strip()
    if not text:
        raise HTTPException(status_code=400, detail="text is required")
    if len(text) > settings.max_user_text_chars:
        raise HTTPException(status_code=400, detail=f"text is too long (max {settings.max_user_text_chars} characters)")
    source = str(payload.get("source", "text"))[:50]
    language = payload.get("language")
    if language is not None:
        language = str(language)[:32]
    return ai_processor.process_input(text, source=source, language=language)


@router.get("/ai/context")
def ai_context() -> dict:
    return {"status": "ok", "phase": 10, "context": ai_processor.get_context_snapshot(), "timestamp": datetime.now(timezone.utc).isoformat()}


@router.get("/automation/actions")
def automation_actions() -> dict:
    """List allowlisted Windows automation actions (validated by backend)."""
    return {"status": "ok", "phase": 10, "actions": automation_service.actions(), "timestamp": datetime.now(timezone.utc).isoformat()}


@router.get("/automation/status")
def automation_status() -> dict:
    return {"status": "ok", "phase": 10, "automation": automation_service.status(), "timestamp": datetime.now(timezone.utc).isoformat()}


@router.get("/automation/audit")
def automation_audit(limit: int = 50) -> dict:
    safe_limit = max(1, min(int(limit or 50), 100))
    return {
        "status": "ok",
        "phase": 10,
        "audit": automation_service.audit(safe_limit),
        "automation": {
            "emergency_stop": automation_service.is_stopped(),
            "pending_confirmations": automation_service.status().get("pending_confirmations", 0),
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def _extract_automation_payload(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    action_id = str(payload.get("action_id", "")).strip()
    params_raw = payload.get("params", {})
    if params_raw is None:
        params_raw = {}
    if not isinstance(params_raw, dict):
        raise HTTPException(status_code=400, detail="params must be an object")
    return action_id, params_raw


@router.post("/automation/preview")
def automation_preview(payload: dict[str, Any] = Body(default_factory=dict)) -> dict:
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Invalid request payload.")
    action_id, params = _extract_automation_payload(payload)
    if not action_id:
        raise HTTPException(status_code=400, detail="action_id is required")
    try:
        return automation_service.preview(action_id, params, source="api")
    except ActionError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.post("/automation/execute")
def automation_execute(payload: dict[str, Any] = Body(default_factory=dict)) -> dict:
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Invalid request payload.")
    action_id, params = _extract_automation_payload(payload)
    confirmed = bool(payload.get("confirmed", False))
    if not action_id:
        raise HTTPException(status_code=400, detail="action_id is required")
    try:
        # Confirmation-required actions must use token confirmation flow; service enforces this.
        return automation_service.execute(action_id, params, confirmed=confirmed, source="api")
    except ActionError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.post("/automation/confirm")
def automation_confirm(payload: dict[str, Any] = Body(default_factory=dict)) -> dict:
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Invalid request payload.")
    confirmation_id = str(payload.get("confirmation_id", "")).strip()
    if not confirmation_id:
        raise HTTPException(status_code=400, detail="confirmation_id is required")
    try:
        return automation_service.confirm(confirmation_id, source="api")
    except ActionError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.post("/automation/stop")
def automation_stop() -> dict:
    return {"ok": True, "type": "automation_stop", "phase": 10, **automation_service.stop(source="api")}


@router.post("/automation/resume")
def automation_resume() -> dict:
    return {"ok": True, "type": "automation_resume", "phase": 10, **automation_service.resume(source="api")}
