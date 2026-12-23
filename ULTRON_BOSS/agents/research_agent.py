"""Specialist Research Agent (only uses approved search providers — never invents links)."""
from __future__ import annotations

from agents.base_agent import BaseAgent
from core.models import AgentResult, AgentStatus, TaskRequest


class ResearchAgent(BaseAgent):
    name = "research"
    display_name = "Research Agent"
    description = "Searches approved providers, summarizes findings, and cites source links."
    phase_ready = 2

    def handle(self, task: TaskRequest) -> AgentResult:
        self.status = AgentStatus.WORKING
        msg = (
            f"[Research Agent — No Search Provider Configured] Query received: '{task.text}'. "
            "Per policy, I never invent search results or links. "
            "Approved free search integration will be added in Phase 2/5."
        )
        self.last_task_summary = "No search provider configured"
        self.status = AgentStatus.IDLE
        return AgentResult(agent_name=self.name, success=True, message=msg, task_id=task.task_id)
