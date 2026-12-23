"""Specialist File Management Agent (safe file ops with confirmation before deletes)."""
from __future__ import annotations

from agents.base_agent import BaseAgent
from core.models import AgentResult, AgentStatus, TaskRequest


class FileManagementAgent(BaseAgent):
    name = "file"
    display_name = "File Management Agent"
    description = "Creates, reads, searches, and organizes files with delete protection."
    phase_ready = 2

    def handle(self, task: TaskRequest) -> AgentResult:
        self.status = AgentStatus.WORKING
        msg = (
            f"[File Management Agent — Phase 1 Scaffold] Request logged: '{task.text}'. "
            "Safe file creation, search, and organization will be activated in Phase 2. "
            "Permanent deletions will always require explicit confirmation."
        )
        self.last_task_summary = "Logged file request (Phase 2 pending)"
        self.status = AgentStatus.IDLE
        return AgentResult(agent_name=self.name, success=True, message=msg, task_id=task.task_id)
