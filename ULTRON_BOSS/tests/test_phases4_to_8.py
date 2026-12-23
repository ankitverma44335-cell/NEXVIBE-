"""Automated tests covering Phases 4–8 and the Phone + Laptop Web HUD server."""
from __future__ import annotations

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import MagicMock, patch

from agents.system_agent import SystemControlAgent
from config.settings import Settings
from core.llm_provider import GeminiProvider, OllamaProvider
from core.master_agent import UltronMasterAgent
from core.models import TaskRequest
from core.startup_manager import StartupManager
from core.system_monitor import get_memory_summary
from database.db import UltronDatabase
from voice.speech_engine import SpeechEngine
from voice.wake_word import WakeWordDetector
from web.server import create_web_server


class TestPhases4To8AndWeb(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmpdir.name)
        self.settings = Settings(
            db_path=self.tmp / "full.db",
            logs_dir=self.tmp / "logs",
            ai_provider="offline",
        )
        self.db = UltronDatabase(self.settings.db_path)
        self.master = UltronMasterAgent(
            settings=self.settings,
            db=self.db,
            workspace_dir=self.tmp / "workspace",
        )

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def test_phase4_speech_engine_honest_fallback(self) -> None:
        engine = SpeechEngine(language="en-IN")
        engine.set_language("hindi")
        self.assertEqual(engine.language, "hi-IN")
        caps = engine.capabilities()
        if not caps["stt_speech_recognition"]:
            res = engine.listen_once()
            self.assertFalse(res.success)
            self.assertIn("pip install", res.error)
        if not caps["tts_pyttsx3"]:
            res = engine.speak("Namaste")
            self.assertFalse(res.success)
            self.assertIn("pip install", res.error)

    def test_phase5_gemini_quota_and_reply(self) -> None:
        provider = GeminiProvider(api_key="test-key", model="gemini-2.0-flash")
        self.assertTrue(provider.is_connected())

        fake_resp = MagicMock()
        fake_resp.read.return_value = json.dumps(
            {"candidates": [{"content": {"parts": [{"text": "Hello Boss from Gemini!"}]}}]}
        ).encode("utf-8")
        fake_resp.__enter__.return_value = fake_resp

        with patch("urllib.request.urlopen", return_value=fake_resp):
            self.assertEqual(provider.generate_reply("hi"), "Hello Boss from Gemini!")

        with patch(
            "urllib.request.urlopen",
            side_effect=urllib.error.HTTPError("https://x", 429, "Quota", {}, None),
        ):
            self.assertIn("quota exhausted", provider.generate_reply("hi").lower())

        ollama = OllamaProvider(base_url="http://127.0.0.1:19999")
        self.assertFalse(ollama.is_connected())

    def test_phase6_system_ram_and_allowlist(self) -> None:
        mem = get_memory_summary()
        self.assertIn("total_mb", mem)
        self.assertIn("available_mb", mem)

        agent = SystemControlAgent(execute_live=False)
        res = agent.handle(TaskRequest(text="check ram usage"))
        self.assertTrue(res.success)
        self.assertIn("Memory Telemetry", res.message)

    def test_phase7_wake_word_and_startup_opt_in(self) -> None:
        detector = WakeWordDetector(phrase="hey ultron")
        self.assertFalse(detector.get_status().enabled)
        self.assertFalse(detector.simulate_detection())

        mgr = StartupManager(startup_dir=self.tmp / "startup", entry_script=self.tmp / "main.py")
        ok_no_confirm, _ = mgr.enable(user_confirmed=False)
        self.assertFalse(ok_no_confirm)
        self.assertFalse(mgr.is_enabled())

        ok_confirm, _ = mgr.enable(user_confirmed=True)
        self.assertTrue(ok_confirm)
        self.assertTrue(mgr.is_enabled())

        ok_disable, _ = mgr.disable()
        self.assertTrue(ok_disable)
        self.assertFalse(mgr.is_enabled())

    def test_phone_and_laptop_web_hud_server(self) -> None:
        server = create_web_server(self.master, host="127.0.0.1", port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as resp:
                html = resp.read().decode("utf-8")
                self.assertEqual(resp.status, 200)
                self.assertIn("ULTRON BOSS", html)

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/manifest.json", timeout=5) as resp:
                manifest = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(manifest["short_name"], "ULTRON")
                self.assertGreaterEqual(len(manifest["icons"]), 2)

            for asset in ("/icon-192.png", "/icon-512.png", "/sw.js"):
                with urllib.request.urlopen(f"http://127.0.0.1:{port}{asset}", timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    self.assertGreater(len(resp.read()), 0)

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/state", timeout=5) as resp:
                state = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(len(state["agents"]), 6)

            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/command",
                data=json.dumps({"text": "status"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(result["success"])
                self.assertEqual(result["agent_name"], "master")
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
