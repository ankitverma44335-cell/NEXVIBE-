"""Automated Phase 2 tests for all 6 upgraded specialist agents."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agents.coding_agent import CodingAgent
from agents.file_agent import FileManagementAgent
from agents.research_agent import ResearchAgent
from agents.security_agent import SecurityAgent, redact_secrets
from agents.system_agent import SystemControlAgent
from agents.voice_agent import VoiceAgent
from core.models import RiskLevel, TaskRequest
from database.db import UltronDatabase


class TestUltronPhase2(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmpdir.name)

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def test_coding_agent_creates_and_tests_calculator(self) -> None:
        agent = CodingAgent(workspace_dir=self.tmp / "projects")
        res = agent.handle(TaskRequest(text="Create a Python calculator"))
        self.assertTrue(res.success)
        self.assertIn("Unit tests: PASSED", res.message)
        self.assertTrue((self.tmp / "projects" / "python_calculator" / "calculator.py").exists())

    def test_coding_agent_script_and_no_overwrite(self) -> None:
        agent = CodingAgent(workspace_dir=self.tmp / "projects")
        res1 = agent.handle(TaskRequest(text="create script demo.py"))
        self.assertTrue(res1.success)
        res2 = agent.handle(TaskRequest(text="create script demo.py"))
        self.assertFalse(res2.success)
        self.assertTrue(res2.requires_approval)

    def test_file_agent_crud_and_security_guards(self) -> None:
        agent = FileManagementAgent(root_dir=self.tmp / "files")
        r_create = agent.handle(TaskRequest(text="create file notes.txt with Hello Hologram"))
        self.assertTrue(r_create.success)

        r_read = agent.handle(TaskRequest(text="read file notes.txt"))
        self.assertTrue(r_read.success)
        self.assertIn("Hello Hologram", r_read.message)

        r_find = agent.handle(TaskRequest(text="find file notes"))
        self.assertTrue(r_find.success)
        self.assertIn("notes.txt", r_find.message)

        r_traversal = agent.handle(TaskRequest(text="read file ../../.env"))
        self.assertFalse(r_traversal.success)
        self.assertEqual(r_traversal.risk_level, RiskLevel.BLOCKED)

        r_delete = agent.handle(TaskRequest(text="delete file notes.txt"))
        self.assertFalse(r_delete.success)
        self.assertTrue(r_delete.requires_approval)

    def test_research_agent_honest_offline_and_local_notes(self) -> None:
        notes_dir = self.tmp / "research"
        notes_dir.mkdir()
        (notes_dir / "python_tips.txt").write_text("Use virtualenv to isolate packages.", encoding="utf-8")

        agent = ResearchAgent(notes_dir=notes_dir)
        r_local = agent.handle(TaskRequest(text="search virtualenv"))
        self.assertTrue(r_local.success)
        self.assertIn("python_tips.txt", r_local.message)

        r_miss = agent.handle(TaskRequest(text="search quantum toaster"))
        self.assertTrue(r_miss.success)
        self.assertIn("never invent search results", r_miss.message)

    def test_security_agent_redaction_and_audit_log(self) -> None:
        db = UltronDatabase(self.tmp / "sec.db")
        db.log_security_event("KEY_TEST", "high", "GEMINI_API_KEY=AIzaSySecret12345678901234567890")
        masked = redact_secrets("GEMINI_API_KEY=AIzaSySecret12345678901234567890")
        self.assertNotIn("AIzaSySecret", masked)

        agent = SecurityAgent(db=db)
        res = agent.handle(TaskRequest(text="show security audit log"))
        self.assertTrue(res.success)
        self.assertNotIn("AIzaSySecret", res.message)
        self.assertIn("KEY_TEST", res.message)

    def test_voice_agent_language_switch_and_diagnostics(self) -> None:
        agent = VoiceAgent()
        res_hi = agent.handle(TaskRequest(text="switch voice to hindi"))
        self.assertTrue(res_hi.success)
        self.assertEqual(agent.language, "hi-IN")

        res_diag = agent.handle(TaskRequest(text="voice status"))
        self.assertTrue(res_diag.success)
        self.assertIn("No audio is being recorded", res_diag.message)

    def test_system_agent_allowlist_and_dry_run(self) -> None:
        agent = SystemControlAgent(execute_live=False)
        r_app = agent.handle(TaskRequest(text="open Notepad"))
        self.assertTrue(r_app.success)
        self.assertFalse(r_app.data["executed"])

        r_site = agent.handle(TaskRequest(text="open YouTube"))
        self.assertTrue(r_site.success)
        self.assertIn("youtube.com", r_site.message)

        r_unknown = agent.handle(TaskRequest(text="open sketchy_script.bat"))
        self.assertFalse(r_unknown.success)


if __name__ == "__main__":
    unittest.main()
