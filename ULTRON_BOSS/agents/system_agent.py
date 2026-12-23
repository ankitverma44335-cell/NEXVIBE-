"""Specialist System Control Agent (safe Windows 11 controls in Phase 6)."""
from __future__ import annotations

from agents.base_agent import BaseAgent
from core.models import AgentResult, AgentStatus, RiskLevel, TaskRequest


class SystemControlAgent(BaseAgent):
    name = "system"
    display_name = "System Control Agent"
    description = "Launches approved apps/websites and manages permitted Windows functions."
    phase_ready = 6

    def handle(self, task: TaskRequest) -> AgentResult:
        self.status = AgentStatus.WORKING
        msg = (
            f"[System Control Agent — Safe Preview] Received: '{task.text}'. "
            "Actual Windows 11 app launching and safe system controls will be enabled in Phase 6 "
            "after permission checks. No system command was executed."
        )
        self.last_task_summary = "Previewed system request (Phase 6 pending)"
        self.status = AgentStatus.IDLE
        return AgentResult(
            agent_name=self.name,
            success=True,
            message=msg,
            task_id=task.task_id,
            risk_level=RiskLevel.MEDIUM,
        )
