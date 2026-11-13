import importlib
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient


class TestZentoPostStatus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app_module = importlib.import_module("app")
        cls.client = TestClient(cls.app_module.http_app)

    def setUp(self):
        self.path = "/barriers/6003791910/0/status"

    def live(self, online=True):
        return {
            "connected": online,
            "online": online,
            "barrier_state": "open" if online else "unknown",
            "last_seen_at": "2026-11-13T19:41:51+00:00" if online else None,
            "status_source": "listener_session_registry",
            "live_status_available": online,
            "physical_execution_enabled": False,
        }

    def test_online_returns_read_only_telemetry(self):
        with (
            patch.object(self.app_module, "require_bridge_key") as auth,
            patch.object(
                self.app_module,
                "read_live_status",
                return_value=self.live(),
            ) as telemetry,
            patch.object(self.app_module, "_run_zento_command") as movement,
        ):
            response = self.client.post(self.path, headers={"X-Bridge-Key": "test"})

        self.assertEqual(response.status_code, 200)
        body = response.json()

        self.assertTrue(body["success"])
        self.assertEqual(body["command"], "status")
        self.assertEqual(body["status"], "accepted")
        self.assertEqual(body["barrier_state"], "open")
        self.assertFalse(body["physical_execution_enabled"])
        self.assertFalse(body["mock"])

        auth.assert_called_once_with("test")
        telemetry.assert_called_once_with("6003791910", 0)
        movement.assert_not_called()

    def test_offline_fails_closed(self):
        with (
            patch.object(self.app_module, "require_bridge_key"),
            patch.object(
                self.app_module,
                "read_live_status",
                return_value=self.live(False),
            ),
            patch.object(self.app_module, "_run_zento_command") as movement,
        ):
            response = self.client.post(self.path)

        self.assertEqual(response.status_code, 503)
        movement.assert_not_called()

    def test_missing_telemetry_fails_closed(self):
        live = self.live()
        live["live_status_available"] = False

        with (
            patch.object(self.app_module, "require_bridge_key"),
            patch.object(
                self.app_module,
                "read_live_status",
                return_value=live,
            ),
        ):
            response = self.client.post(self.path)

        self.assertEqual(response.status_code, 503)

    def test_authentication_rejection(self):
        from fastapi import HTTPException

        with (
            patch.object(
                self.app_module,
                "require_bridge_key",
                side_effect=HTTPException(status_code=401, detail="Unauthorized"),
            ),
            patch.object(self.app_module, "read_live_status") as telemetry,
        ):
            response = self.client.post(self.path)

        self.assertEqual(response.status_code, 401)
        telemetry.assert_not_called()


if __name__ == "__main__":
    unittest.main()
