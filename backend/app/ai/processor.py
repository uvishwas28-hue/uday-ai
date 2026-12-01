from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from app.ai.intent_engine import detect_intent
from app.automation.actions import ActionError
from app.automation.service import automation_service


class AIProcessor:
    """Session-scoped natural language processor with context and safe action proposals."""

    def __init__(self, max_history: int = 20) -> None:
        self.max_history = max_history
        self.history: list[dict[str, Any]] = []
        self.context: dict[str, Any] = {
            "language_preference": "mixed",
            "last_intent": None,
            "last_action_id": None,
            "pending_confirmation_id": None,
            "pending_action_id": None,
            "last_source": None,
        }

    def _timestamp(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _append_history(self, role: str, text: str, meta: dict[str, Any] | None = None) -> None:
        self.history.append(
            {
                "role": role,
                "text": text,
                "timestamp": self._timestamp(),
                **(meta or {}),
            }
        )
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history :]

    def get_context_snapshot(self) -> dict[str, Any]:
        return {
            "phase": 10,
            "history_count": len(self.history),
            "last_turns": self.history[-6:],
            "context": dict(self.context),
        }

    def _is_confirmation_reply(self, cleaned: str) -> bool | None:
        yes = {
            "yes", "y", "confirm", "ok", "okay", "sure", "proceed", "do it",
            "haan", "ha", "han", "ji", "theek hai", "thik hai", "kar do", "chalao",
        }
        no = {
            "no", "n", "cancel", "stop", "dont", "don't", "never mind",
            "nahi", "nahin", "mat karo", "rehne do", "cancel karo",
        }
        t = cleaned.strip().lower()
        t = re.sub(r"[\s\.,!]+$", "", t)
        if t in yes:
            return True
        if t in no:
            return False
        return None

    def _build_action_proposal(self, intent, source: str) -> dict[str, Any] | None:
        if not intent.action_id:
            return None
        try:
            preview = automation_service.preview(intent.action_id, intent.action_params or {}, source=f"ai:{source}")
        except ActionError as e:
            return {
                "error": str(e),
                "action_id": intent.action_id,
                "params": intent.action_params or {},
            }

        p = preview.get("preview", {})
        return {
            "action_id": intent.action_id,
            "params": p.get("params", intent.action_params or {}),
            "requires_confirmation": bool(preview.get("requires_confirmation", False)),
            "confirmation_id": preview.get("confirmation_id"),
            "confirmation_expires_at": preview.get("confirmation_expires_at"),
            "risk": p.get("risk"),
            "title": p.get("title"),
            "summary": p.get("summary"),
            "preview": p.get("preview", {}),
        }

    def process_input(self, text: str, source: str = "text", language: str | None = None) -> dict[str, Any]:
        cleaned = (text or "").strip()
        if len(cleaned) > 1000:
            cleaned = cleaned[:1000]
        if not cleaned:
            response_text = "I did not receive any command. Please type or speak your request."
            result = {
                "ok": False,
                "phase": 10,
                "response_text": response_text,
                "response_type": "clarification",
                "intent": "empty_input",
                "confidence": 1.0,
                "cleaned_text": "",
                "source": source,
                "language": language or "unknown",
                "action_proposal": None,
                "timestamp": self._timestamp(),
                "context": dict(self.context),
            }
            self._append_history("assistant", response_text, {"response_type": "clarification"})
            return result

        self._append_history("user", cleaned, {"source": source, "language": language})
        self.context["last_source"] = source
        if language:
            self.context["language_preference"] = language

        # Conversational confirmation/cancel for pending automation confirmations (AI -> validated automation flow)
        confirm_reply = self._is_confirmation_reply(cleaned)
        pending_confirmation_id = self.context.get("pending_confirmation_id")
        if pending_confirmation_id and confirm_reply is not None:
            if confirm_reply:
                try:
                    exec_result = automation_service.confirm(pending_confirmation_id, source=f"ai:{source}:confirm")
                    self.context["pending_confirmation_id"] = None
                    self.context["pending_action_id"] = None
                    response_text = f"Confirmed and executed: {exec_result.get('execution', {}).get('title') or 'action'}."
                    response_type = "action_result"
                    intent_name = "automation_confirmed"
                    action_proposal = {
                        "executed": True,
                        "confirmation_id": pending_confirmation_id,
                        "execution": exec_result.get("execution"),
                    }
                except ActionError as e:
                    self.context["pending_confirmation_id"] = None
                    self.context["pending_action_id"] = None
                    response_text = f"Confirmation failed: {e}"
                    response_type = "error"
                    intent_name = "automation_confirm_failed"
                    action_proposal = {"executed": False, "confirmation_id": pending_confirmation_id, "error": str(e)}
            else:
                self.context["pending_confirmation_id"] = None
                self.context["pending_action_id"] = None
                response_text = "Okay, cancelled the pending action. No system action was executed."
                response_type = "cancelled"
                intent_name = "automation_cancelled"
                action_proposal = {"cancelled": True}

            self.context["last_intent"] = intent_name
            self._append_history("assistant", response_text, {"intent": intent_name, "response_type": response_type})
            return {
                "ok": response_type != "error",
                "phase": 10,
                "response_text": response_text,
                "response_type": response_type,
                "intent": intent_name,
                "confidence": 1.0,
                "cleaned_text": cleaned,
                "source": source,
                "language": language or self.context.get("language_preference", "mixed"),
                "action_proposal": action_proposal,
                "timestamp": self._timestamp(),
                "context": dict(self.context),
            }

        # If user sent a new command while a confirmation is pending, expire it in context (backend TTL still applies)
        if pending_confirmation_id and confirm_reply is None:
            self.context["pending_confirmation_id"] = None
            self.context["pending_action_id"] = None

        intent = detect_intent(cleaned)
        self.context["last_intent"] = intent.intent
        if intent.action_id:
            self.context["last_action_id"] = intent.action_id

        action_proposal = self._build_action_proposal(intent, source) if intent.needs_action_preview else None
        if action_proposal and action_proposal.get("confirmation_id"):
            self.context["pending_confirmation_id"] = action_proposal["confirmation_id"]
            self.context["pending_action_id"] = action_proposal.get("action_id")
        elif action_proposal and action_proposal.get("requires_confirmation") and not action_proposal.get("confirmation_id"):
            # preview failed to generate confirmation for some reason
            self.context["pending_confirmation_id"] = None
            self.context["pending_action_id"] = None

        # Compose response text
        if intent.clarification_question:
            response_text = intent.clarification_question
            response_type = "clarification"
        elif action_proposal and action_proposal.get("error"):
            response_text = f"I understood your request, but I cannot safely prepare that action: {action_proposal['error']}"
            response_type = "error"
        elif intent.action_id and intent.needs_action_preview:
            title = (action_proposal or {}).get("title") or intent.action_id
            risk = (action_proposal or {}).get("risk") or "medium"
            if (action_proposal or {}).get("requires_confirmation"):
                response_text = (
                    f"I can prepare '{title}' (risk: {risk}). "
                    "I will not execute it without your explicit confirmation. Please review the preview and confirm or cancel."
                )
            else:
                response_text = (
                    f"I can prepare '{title}' (risk: {risk}). "
                    "This action is allowlisted as low-risk; you can run it from the automation preview panel."
                )
            response_type = "action_proposal"
        elif intent.answer_text:
            response_text = intent.answer_text
            response_type = "answer"
        else:
            response_text = "I understood part of your request, but I need a clearer instruction to continue safely."
            response_type = "clarification"

        self._append_history(
            "assistant",
            response_text,
            {
                "intent": intent.intent,
                "confidence": intent.confidence,
                "action_id": intent.action_id,
                "response_type": response_type,
                "source": source,
                "language": language or self.context.get("language_preference", "mixed"),
            },
        )

        return {
            "ok": response_type not in {"error"},
            "phase": 10,
            "response_text": response_text,
            "response_type": response_type,
            "intent": intent.intent,
            "confidence": intent.confidence,
            "cleaned_text": cleaned,
            "source": source,
            "language": language or self.context.get("language_preference", "mixed"),
            "action_proposal": action_proposal,
            "timestamp": self._timestamp(),
            "context": {
                "last_intent": self.context.get("last_intent"),
                "last_action_id": self.context.get("last_action_id"),
                "pending_confirmation_id": self.context.get("pending_confirmation_id"),
            },
        }


ai_processor = AIProcessor()
