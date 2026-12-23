"""Automated tests verifying ULTRON BOSS Phase 1 core, agents, security, and DB."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from config.settings import Settings, load_settings
from core.llm_provider import GeminiProviderStub, OllamaProviderStub, OfflineRuleProvider
from core.master_agent import UltronMasterAgent
from core.models import RiskLevel
from core.permission_manager import PermissionManager
from core.task_router import TaskRouter
from database.db import UltronDatabase


class TestUltronPhase1(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        tmp_path = Path(self._tmpdir.name)
        self.settings = Settings(
            db_path=tmp_path / "test_ultron.db",
            logs_dir=tmp_path / "logs",
            ai_provider="offline",
        )
        self.db = UltronDatabase(self.settings.db_path)
        self.master = UltronMasterAgent(
            settings=self.settings,
            db=self.db,
            workspace_dir=tmp_path / "workspace",
        )

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def test_six_specialist_agents_registered(self) -> None:
        names = set(self.master.agent_manager.agent_names())
        self.assertEqual(names, {"coding", "voice", "system", "research", "file", "security"})

    def test_task_router_mapping(self) -> None:
        router = TaskRouter()
        self.assertEqual(router.route("open Notepad"), "system")
        self.assertEqual(router.route("Create a Python calculator"), "coding")
        self.assertEqual(router.route("find file report.pdf"), "file")
        self.assertEqual(router.route("search python docs"), "research")
        self.assertEqual(router.route("listen to my voice"), "voice")
        self.assertEqual(router.route("security audit"), "security")
        self.assertEqual(router.route("hello ultron"), "master")

    def test_permission_manager_blocks_and_flags(self) -> None:
        pm = PermissionManager()
        risk, req, _ = pm.assess_command("format c:")
        self.assertEqual(risk, RiskLevel.BLOCKED)
        self.assertTrue(req)

        risk, req, _ = pm.assess_command("delete my old photos")
        self.assertEqual(risk, RiskLevel.HIGH)
        self.assertTrue(req)

        risk, req, _ = pm.assess_command("status")
        self.assertEqual(risk, RiskLevel.LOW)
        self.assertFalse(req)

    def test_master_agent_builtin_commands_and_history(self) -> None:
        r_status = self.master.process_command("status")
        self.assertTrue(r_status.success)
        self.assertIn("Offline Rule Engine", r_status.message)

        r_agents = self.master.process_command("agents")
        self.assertTrue(r_agents.success)
        self.assertIn("Coding Agent", r_agents.message)
        self.assertIn("Security Agent", r_agents.message)

        r_hist = self.master.process_command("history")
        self.assertTrue(r_hist.success)
        self.assertIn("status", r_hist.message)

    def test_master_agent_routing_and_security_block(self) -> None:
        r_sys = self.master.process_command("open Notepad")
        self.assertTrue(r_sys.success)
        self.assertEqual(r_sys.agent_name, "system")
        self.assertIn("Allow-listed app", r_sys.message)

        r_code = self.master.process_command("Create a Python calculator")
        self.assertTrue(r_code.success)
        self.assertEqual(r_code.agent_name, "coding")

        r_block = self.master.process_command("shutdown now")
        self.assertFalse(r_block.success)
        self.assertEqual(r_block.risk_level, RiskLevel.BLOCKED)
        events = self.db.get_recent_security_events()
        self.assertGreaterEqual(len(events), 1)
        self.assertEqual(events[0]["event_type"], "COMMAND_BLOCKED")

    def test_ai_providers_are_honest(self) -> None:
        offline = OfflineRuleProvider()
        self.assertTrue(offline.is_connected())

        gemini = GeminiProviderStub(api_key="", model="gemini-2.0-flash")
        self.assertFalse(gemini.is_connected())

        ollama = OllamaProviderStub(base_url="http://localhost:11434", model="llama3.2:1b")
        self.assertFalse(ollama.is_connected())

    def test_env_file_loader(self) -> None:
        env_file = Path(self._tmpdir.name) / ".env"
        env_file.write_text("ULTRON_TEST_KEY=hello_ultron\n", encoding="utf-8")
        old_val = os.environ.pop("ULTRON_TEST_KEY", None)
        try:
            load_settings(env_path=env_file)
            self.assertEqual(os.environ.get("ULTRON_TEST_KEY"), "hello_ultron")
        finally:
            os.environ.pop("ULTRON_TEST_KEY", None)
            if old_val is not None:
                os.environ["ULTRON_TEST_KEY"] = old_val

    def test_desktop_module_imports(self) -> None:
        import desktop.app  # noqa: F401
        import desktop.theme  # noqa: F401


if __name__ == "__main__":
    unittest.main()
