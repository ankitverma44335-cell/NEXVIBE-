"""Specialist Voice Agent (STT/TTS Hindi & English in Phase 4, wake word in Phase 7)."""
from __future__ import annotations

from agents.base_agent import BaseAgent
from core.models import AgentResult, AgentStatus, TaskRequest


class VoiceAgent(BaseAgent):
    name = "voice"
    display_name = "Voice Agent"
    description = "Handles microphone input (STT), TTS (Hindi & English), and future wake word."
    phase_ready = 4

    def handle(self, task: TaskRequest) -> AgentResult:
        self.status = AgentStatus.WORKING
        msg = (
            "[Voice Agent — Not Yet Enabled] Microphone STT, offline Windows SAPI5 TTS, "
            "and Hindi/English voice support are scheduled for Phase 4. "
            "Wake word ('Hey ULTRON') is scheduled for Phase 7. "
            "No audio is being recorded or transmitted."
        )
        self.last_task_summary = "Voice engine idle (Phase 4 pending)"
        self.status = AgentStatus.IDLE
        return AgentResult(agent_name=self.name, success=True, message=msg, task_id=task.task_id)
