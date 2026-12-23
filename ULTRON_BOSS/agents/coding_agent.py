"""Specialist Coding Agent (scaffolded in Phase 1, expanded in Phase 2)."""
from __future__ import annotations

from agents.base_agent import BaseAgent
from core.models import AgentResult, AgentStatus, TaskRequest


class CodingAgent(BaseAgent):
    name = "coding"
    display_name = "Coding Agent"
    description = "Writes code, creates project files, runs tests, and explains changes."
    phase_ready = 2

    def handle(self, task: TaskRequest) -> AgentResult:
        self.status = AgentStatus.WORKING
        msg = (
            f"[Coding Agent — Phase 1 Scaffold] Task logged: '{task.text}'. "
            "Full file generation, bug-fixing, and test runner execution will be activated in Phase 2. "
            "I will always ask before modifying existing project files."
        )
        self.last_task_summary = "Logged coding task (Phase 2 pending)"
        self.status = AgentStatus.IDLE
        return AgentResult(agent_name=self.name, success=True, message=msg, task_id=task.task_id)
