"""Automated Phase 3 tests: Hinglish/confidence routing, approval queue, and DB search/stats."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from config.settings import Settings
from core.approval_manager import ApprovalManager
from core.master_agent import UltronMasterAgent
from core.models import RiskLevel
from core.task_router import TaskRouter
from database.db import UltronDatabase


class TestUltronPhase3(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmpdir.name)
        self.settings = Settings(
            db_path=self.tmp / "phase3.db",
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

    def test_router_confidence_and_hinglish(self) -> None:
        router = TaskRouter()
        d_sys = router.decide("notepad kholo")
        self.assertEqual(d_sys.agent_name, "system")
        self.assertGreaterEqual(d_sys.confidence, 0.75)

        d_prefix = router.decide("open notepad")
        self.assertEqual(d_prefix.agent_name, "system")
        self.assertGreaterEqual(d_prefix.confidence, 0.90)

        d_code = router.decide("python code likho bug fix")
        self.assertEqual(d_code.agent_name, "coding")
        self.assertGreaterEqual(d_code.confidence, 0.75)

        d_file = router.decide("file dhundho report")
        self.assertEqual(d_file.agent_name, "file")

        d_app = router.decide("approve AB12CD")
        self.assertEqual(d_app.agent_name, "master")

    def test_approval_manager_excludes_blocked(self) -> None:
        am = ApprovalManager()
        self.assertIsNone(am.create_request("t1", "format c:", "security", RiskLevel.BLOCKED, "blocked"))
        req = am.create_request("t2", "delete file old.txt", "file", RiskLevel.HIGH, "needs approval")
        self.assertIsNotNone(req)
        assert req is not None
        self.assertEqual(len(am.list_pending()), 1)
        resolved = am.resolve(req.approval_id)
        self.assertIsNotNone(resolved)
        self.assertEqual(len(am.list_pending()), 0)

    def test_master_approval_queue_approve_and_deny(self) -> None:
        # 1. Queue a HIGH-risk request and deny it
        r1 = self.master.process_command("delete file secret_draft.txt")
        self.assertFalse(r1.success)
        self.assertTrue(r1.requires_approval)
        aid1 = r1.data["approval_id"]

        r_list = self.master.process_command("approvals")
        self.assertIn(aid1, r_list.message)

        r_deny = self.master.process_command(f"deny {aid1}")
        self.assertTrue(r_deny.success)
        self.assertIn("BOSS DENIED", r_deny.message)

        # 2. Queue another HIGH-risk request and approve it
        r2 = self.master.process_command("delete file temp.txt")
        aid2 = r2.data["approval_id"]
        r_ok = self.master.process_command(f"approve {aid2}")
        self.assertTrue(r_ok.success)
        self.assertIn("BOSS APPROVED", r_ok.message)

        # 3. Verify BLOCKED never gets queued
        r_blk = self.master.process_command("shutdown now")
        self.assertEqual(r_blk.risk_level, RiskLevel.BLOCKED)
        self.assertEqual(len(self.master.approvals.list_pending()), 0)

    def test_database_search_and_stats(self) -> None:
        self.master.process_command("open Notepad")
        self.master.process_command("Create a Python calculator")
        self.master.process_command("shutdown now")

        only_coding = self.db.search_tasks(agent_filter="coding")
        self.assertEqual(len(only_coding), 1)
        self.assertIn("calculator", only_coding[0]["user_command"].lower())

        query_hits = self.db.search_tasks(query="Notepad")
        self.assertEqual(len(query_hits), 1)

        stats = self.db.get_task_stats()
        self.assertGreaterEqual(stats["total"], 3)
        self.assertEqual(stats["blocked"], 1)

    def test_dialogs_module_imports(self) -> None:
        import desktop.dialogs  # noqa: F401


if __name__ == "__main__":
    unittest.main()
