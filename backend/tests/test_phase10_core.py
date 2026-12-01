from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

# Ensure backend package imports work when running from backend/tests or backend/
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.automation.actions import ActionError, list_actions, preview_action
from app.automation.service import AutomationService
from app.ai.intent_engine import detect_intent, normalize_text
from app.core.config import settings


class TestIntentEngine(unittest.TestCase):
    def test_normalize_strips_wake_word(self):
        self.assertEqual(normalize_text("Hey UDAY open chrome"), "open chrome")

    def test_english_open_chrome(self):
        result = detect_intent("open chrome")
        self.assertEqual(result.action_id, "open_chrome")
        self.assertTrue(result.needs_action_preview)

    def test_hindi_time_command(self):
        result = detect_intent("samay batao")
        self.assertEqual(result.action_id, "get_current_time")

    def test_hinglish_volume(self):
        result = detect_intent("volume badhao")
        self.assertEqual(result.action_id, "volume_up")

    def test_sensitive_shutdown_requires_preview(self):
        result = detect_intent("shutdown my computer")
        self.assertEqual(result.action_id, "shutdown_computer")
        self.assertTrue(result.needs_action_preview)

    def test_unsupported_file_search_is_safe(self):
        result = detect_intent("search for a file")
        self.assertIsNone(result.action_id)
        self.assertTrue(result.answer_text or result.clarification_question)


class TestActionValidation(unittest.TestCase):
    def test_actions_registered(self):
        actions = list_actions()
        ids = {a["id"] for a in actions}
        self.assertIn("open_chrome", ids)
        self.assertIn("shutdown_computer", ids)

    def test_open_url_rejects_non_http(self):
        with self.assertRaises(ActionError):
            preview_action("open_url", {"url": "file:///C:/Windows/System32/cmd.exe"})

    def test_open_url_rejects_embedded_credentials(self):
        with self.assertRaises(ActionError):
            preview_action("open_url", {"url": "https://user:pass@example.com"})

    def test_create_folder_restricted_outside_user_dirs(self):
        with self.assertRaises(ActionError):
            preview_action("create_folder", {"path": r"C:\Windows\UDAY-AI-TEST"})

    def test_create_folder_allows_desktop_subfolder(self):
        desktop = Path.home() / "Desktop" / "UDAY-AI-Phase10-Test"
        preview = preview_action("create_folder", {"path": str(desktop)})
        self.assertEqual(preview["action_id"], "create_folder")
        self.assertTrue(preview["requires_confirmation"])
        self.assertIn("resolved_path", preview.get("preview", {}))

    def test_shutdown_delay_validation(self):
        with self.assertRaises(ActionError):
            preview_action("shutdown_computer", {"delay_seconds": 5})
        with self.assertRaises(ActionError):
            preview_action("shutdown_computer", {"delay_seconds": 9999})

    def test_control_char_rejected(self):
        with self.assertRaises(ActionError):
            preview_action("search_google", {"query": "hello\x00world"})


class TestAutomationServiceSecurity(unittest.TestCase):
    def setUp(self):
        self.svc = AutomationService(confirmation_ttl_seconds=120, audit_limit=50)

    def test_sensitive_preview_requires_confirmation_token(self):
        result = self.svc.preview("take_screenshot", {}, source="test")
        self.assertTrue(result["requires_confirmation"])
        self.assertTrue(result["confirmation_id"])

    def test_direct_execute_blocked_for_confirmation_required_action(self):
        self.svc.preview("take_screenshot", {}, source="test")
        with self.assertRaises(ActionError):
            self.svc.execute("take_screenshot", {}, confirmed=False, source="test")

    def test_emergency_stop_blocks_execute_and_confirm(self):
        preview = self.svc.preview("take_screenshot", {}, source="test")
        token = preview["confirmation_id"]
        self.svc.stop("test stop", source="test")
        with self.assertRaises(ActionError):
            self.svc.confirm(token, source="test")
        self.svc.resume(source="test")
        # token was cleared by stop
        with self.assertRaises(ActionError):
            self.svc.confirm(token, source="test")

    def test_audit_records_preview_and_denial(self):
        try:
            self.svc.execute("take_screenshot", {}, confirmed=False, source="test")
        except ActionError:
            pass
        audit = self.svc.audit(limit=20)
        types = [e.get("type") for e in audit]
        self.assertTrue(any(t in {"automation_execute", "automation_preview"} for t in types))

    def test_unknown_action_denied(self):
        with self.assertRaises(ActionError):
            self.svc.preview("run_arbitrary_command", {"cmd": "whoami"}, source="test")


class TestConfig(unittest.TestCase):
    def test_security_limits_present(self):
        self.assertGreaterEqual(settings.max_user_text_chars, 100)
        self.assertGreaterEqual(settings.max_ws_message_chars, 1000)


class TestApiContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from fastapi.testclient import TestClient
            from app.main import app
        except Exception as e:
            raise unittest.SkipTest(f"FastAPI TestClient unavailable: {e}")
        cls.client = TestClient(app)

    def test_health(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json().get("status"), "ok")

    def test_automation_actions_list(self):
        r = self.client.get("/api/automation/actions")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertIn("actions", data)

    def test_automation_audit_endpoint(self):
        r = self.client.get("/api/automation/audit?limit=5")
        self.assertEqual(r.status_code, 200)
        self.assertIn("audit", r.json())

    def test_ai_process_validation(self):
        r = self.client.post("/api/ai/process", json={"text": ""})
        self.assertEqual(r.status_code, 400)
        r2 = self.client.post("/api/ai/process", json={"text": "x" * (settings.max_user_text_chars + 1)})
        self.assertEqual(r2.status_code, 400)

    def test_confirmation_required_action_cannot_be_executed_directly(self):
        r = self.client.post("/api/automation/execute", json={"action_id": "take_screenshot", "params": {}, "confirmed": False})
        self.assertEqual(r.status_code, 400)


if __name__ == "__main__":
    unittest.main()
