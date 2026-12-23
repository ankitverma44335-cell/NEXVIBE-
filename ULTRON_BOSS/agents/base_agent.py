"""Abstract base class for all ULTRON BOSS specialist agents."""
from __future__ import annotations

from abc import ABC, abstractmethod

from core.models import AgentResult, AgentStatus, TaskRequest


class BaseAgent(ABC):
    """Common contract enabling plug-and-play specialist agents."""

    name: str = "base"
    display_name: str = "Base Agent"
    description: str = "Abstract specialist agent."
    phase_ready: int = 2

    def __init__(self) -> None:
        self.status: AgentStatus = AgentStatus.IDLE
        self.last_task_summary: str = "Ready"

    @abstractmethod
    def handle(self, task: TaskRequest) -> AgentResult:
        """Process a routed TaskRequest and return an honest AgentResult."""

    def info(self) -> dict[str, str]:
        return {
            "name": self.name,
            "display_name": self.display_name,
            "status": self.status.value,
            "description": self.description,
            "last_task": self.last_task_summary,
            "phase_ready": f"Phase {self.phase_ready}",
        }
