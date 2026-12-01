from __future__ import annotations

import threading
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from .actions import ActionError, execute_action, list_actions, preview_action


def _safe_meta_value(value: Any, max_len: int = 200) -> Any:
    if value is None or isinstance(value, (bool, int, float)):
        return value
    text = str(value)
    if len(text) > max_len:
        return text[: max_len - 1] + "..."
    return text


class AutomationService:
    """Allowlisted automation execution with preview, confirmations, emergency stop, and audit trail."""

    def __init__(self, confirmation_ttl_seconds: int = 180, audit_limit: int = 100) -> None:
        self.confirmation_ttl_seconds = confirmation_ttl_seconds
        self.audit_limit = audit_limit
        self._pending: dict[str, dict[str, Any]] = {}
        self._history: list[dict[str, Any]] = []
        self._audit: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        self._emergency_stop = threading.Event()  # when set, block new executions

    def is_stopped(self) -> bool:
        return self._emergency_stop.is_set()

    def _utc_now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _cleanup_expired_locked(self) -> None:
        now = datetime.now(timezone.utc)
        expired = [k for k, v in self._pending.items() if v.get("expires_at_dt") and v["expires_at_dt"] < now]
        for k in expired:
            pending = self._pending.pop(k, None)
            if pending:
                self._append_audit_locked(
                    "confirmation_expired",
                    status="expired",
                    action_id=pending.get("action_id"),
                    confirmation_id=k,
                    requires_confirmation=True,
                    message="Pending confirmation expired before execution.",
                )

    def _record(self, record: dict[str, Any]) -> None:
        self._history.insert(0, record)
        self._history = self._history[:50]

    def _append_audit_locked(
        self,
        event_type: str,
        *,
        status: str,
        action_id: str | None = None,
        confirmation_id: str | None = None,
        requires_confirmation: bool | None = None,
        source: str | None = None,
        message: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        entry = {
            "id": str(uuid.uuid4()),
            "type": event_type,
            "status": status,
            "action_id": action_id,
            "confirmation_id": confirmation_id,
            "requires_confirmation": requires_confirmation,
            "source": source,
            "message": _safe_meta_value(message, 300) if message is not None else None,
            "details": details or {},
            "timestamp": self._utc_now(),
        }
        self._audit.insert(0, entry)
        self._audit = self._audit[: self.audit_limit]

    def record_audit(
        self,
        event_type: str,
        *,
        status: str,
        action_id: str | None = None,
        confirmation_id: str | None = None,
        requires_confirmation: bool | None = None,
        source: str | None = None,
        message: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        with self._lock:
            self._append_audit_locked(
                event_type,
                status=status,
                action_id=action_id,
                confirmation_id=confirmation_id,
                requires_confirmation=requires_confirmation,
                source=source,
                message=message,
                details=details,
            )

    def stop(self, reason: str = "Emergency stop activated by user", source: str | None = None) -> dict[str, Any]:
        with self._lock:
            self._emergency_stop.set()
            # cancel pending confirmations
            cancelled = len(self._pending)
            self._pending.clear()
            record = {
                "id": str(uuid.uuid4()),
                "type": "emergency_stop",
                "status": "stopped",
                "message": reason,
                "cancelled_pending_confirmations": cancelled,
                "timestamp": self._utc_now(),
            }
            self._record(record)
            self._append_audit_locked(
                "emergency_stop",
                status="stopped",
                source=source,
                message=reason,
                details={"cancelled_pending_confirmations": cancelled},
            )
        return {"stopped": True, "cancelled_pending_confirmations": cancelled, "message": reason}

    def resume(self, source: str | None = None) -> dict[str, Any]:
        with self._lock:
            self._emergency_stop.clear()
            record = {
                "id": str(uuid.uuid4()),
                "type": "automation_resume",
                "status": "resumed",
                "message": "Automation execution resumed",
                "timestamp": self._utc_now(),
            }
            self._record(record)
            self._append_audit_locked("automation_resume", status="resumed", source=source, message="Automation execution resumed")
        return {"stopped": False, "message": "Automation execution resumed"}

    def status(self) -> dict[str, Any]:
        with self._lock:
            self._cleanup_expired_locked()
            return {
                "emergency_stop": self._emergency_stop.is_set(),
                "pending_confirmations": len(self._pending),
                "history_count": len(self._history),
                "audit_count": len(self._audit),
                "recent_history": list(self._history[:10]),
                "recent_audit": list(self._audit[:20]),
            }

    def audit(self, limit: int = 50) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit or 50), self.audit_limit))
        with self._lock:
            self._cleanup_expired_locked()
            return list(self._audit[:limit])

    def actions(self) -> list[dict[str, Any]]:
        return list_actions()

    def preview(self, action_id: str, params: dict[str, Any] | None = None, source: str | None = None) -> dict[str, Any]:
        try:
            preview = preview_action(action_id, params)
        except ActionError as e:
            self.record_audit(
                "automation_preview",
                status="denied",
                action_id=action_id,
                requires_confirmation=None,
                source=source,
                message=str(e),
            )
            raise

        with self._lock:
            self._cleanup_expired_locked()
            confirmation_id = None
            expires_at = None
            if preview.get("requires_confirmation"):
                confirmation_id = str(uuid.uuid4())
                expires_dt = datetime.now(timezone.utc) + timedelta(seconds=self.confirmation_ttl_seconds)
                self._pending[confirmation_id] = {
                    "action_id": action_id,
                    "params": preview.get("params", {}),
                    "preview": preview,
                    "created_at": self._utc_now(),
                    "expires_at": expires_dt.isoformat(),
                    "expires_at_dt": expires_dt,
                    "source": source,
                }
                expires_at = expires_dt.isoformat()
            self._append_audit_locked(
                "automation_preview",
                status="ready",
                action_id=action_id,
                confirmation_id=confirmation_id,
                requires_confirmation=bool(preview.get("requires_confirmation")),
                source=source,
                message=preview.get("summary") or preview.get("title"),
            )

        return {
            "ok": True,
            "type": "automation_preview",
            "preview": preview,
            "requires_confirmation": preview.get("requires_confirmation", False),
            "confirmation_id": confirmation_id,
            "confirmation_expires_at": expires_at,
            "emergency_stop": self.is_stopped(),
        }

    def execute(self, action_id: str, params: dict[str, Any] | None = None, confirmed: bool = False, source: str | None = None) -> dict[str, Any]:
        if self.is_stopped():
            self.record_audit("automation_execute", status="blocked", action_id=action_id, source=source, message="Emergency stop is active.")
            raise ActionError("Emergency stop is active. Resume automation before executing actions.")

        try:
            preview = preview_action(action_id, params)
        except ActionError as e:
            self.record_audit("automation_execute", status="denied", action_id=action_id, source=source, message=str(e))
            raise

        if preview.get("requires_confirmation"):
            # Security hardening: confirmation-required actions must go through token-based confirmation flow.
            self.record_audit(
                "automation_execute",
                status="denied",
                action_id=action_id,
                requires_confirmation=True,
                source=source,
                message="Direct execute blocked; confirmation token required.",
            )
            raise ActionError("This action requires explicit confirmation. Preview it and confirm using the confirmation token/flow before execution.")

        try:
            result = execute_action(action_id, params)
        except ActionError as e:
            self.record_audit(
                "automation_execute",
                status="failed",
                action_id=action_id,
                requires_confirmation=False,
                source=source,
                message=str(e),
            )
            raise

        record = {
            "id": str(uuid.uuid4()),
            "type": "automation_execution",
            "status": "completed",
            "action_id": action_id,
            "title": preview.get("title"),
            "params": preview.get("params", {}),
            "result": result.get("result"),
            "timestamp": self._utc_now(),
        }
        with self._lock:
            self._record(record)
            self._append_audit_locked(
                "automation_execute",
                status="completed",
                action_id=action_id,
                requires_confirmation=False,
                source=source,
                message=preview.get("title"),
            )
        return {"ok": True, "type": "automation_result", "execution": result}

    def confirm(self, confirmation_id: str, source: str | None = None) -> dict[str, Any]:
        if self.is_stopped():
            self.record_audit(
                "automation_confirm",
                status="blocked",
                confirmation_id=confirmation_id,
                source=source,
                message="Emergency stop is active.",
            )
            raise ActionError("Emergency stop is active. Resume automation before confirming actions.")
        with self._lock:
            self._cleanup_expired_locked()
            pending = self._pending.pop(confirmation_id, None)
        if not pending:
            self.record_audit(
                "automation_confirm",
                status="denied",
                confirmation_id=confirmation_id,
                source=source,
                message="Confirmation not found or expired.",
            )
            raise ActionError("Confirmation not found or expired. Please preview the action again.")

        action_id = pending["action_id"]
        params = pending.get("params") or {}
        try:
            result = execute_action(action_id, params)
        except ActionError as e:
            self.record_audit(
                "automation_confirm",
                status="failed",
                action_id=action_id,
                confirmation_id=confirmation_id,
                requires_confirmation=True,
                source=source,
                message=str(e),
            )
            raise

        preview = pending.get("preview", {})
        record = {
            "id": str(uuid.uuid4()),
            "type": "automation_execution",
            "status": "completed",
            "confirmation_id": confirmation_id,
            "action_id": action_id,
            "title": preview.get("title"),
            "params": params,
            "result": result.get("result"),
            "timestamp": self._utc_now(),
        }
        with self._lock:
            self._record(record)
            self._append_audit_locked(
                "automation_confirm",
                status="completed",
                action_id=action_id,
                confirmation_id=confirmation_id,
                requires_confirmation=True,
                source=source,
                message=preview.get("title"),
            )
        return {"ok": True, "type": "automation_result", "execution": result, "confirmed": True}


automation_service = AutomationService()
