"""Agent registry and lifecycle manager for ULTRON BOSS."""
from __future__ import annotations

from agents.base_agent import BaseAgent
from agents.coding_agent import CodingAgent
from agents.file_agent import FileManagementAgent
from agents.research_agent import ResearchAgent
from agents.security_agent import SecurityAgent
from agents.system_agent import SystemControlAgent
from agents.voice_agent import VoiceAgent
from core.permission_manager import PermissionManager


class AgentManager:
    """Maintains all registered specialist agents and allows adding new ones."""

    def __init__(self, permission_manager: PermissionManager | None = None) -> None:
        self._agents: dict[str, BaseAgent] = {}
        self._permission_manager = permission_manager or PermissionManager()
        self._register_defaults()

    def _register_defaults(self) -> None:
        for agent in (
            CodingAgent(),
            VoiceAgent(),
            SystemControlAgent(),
            ResearchAgent(),
            FileManagementAgent(),
            SecurityAgent(self._permission_manager),
        ):
            self.register(agent)

    def register(self, agent: BaseAgent) -> None:
        self._agents[agent.name] = agent

    def get(self, name: str) -> BaseAgent | None:
        return self._agents.get(name)

    def list_agents(self) -> list[dict[str, str]]:
        return [agent.info() for agent in self._agents.values()]

    def agent_names(self) -> list[str]:
        return list(self._agents.keys())
