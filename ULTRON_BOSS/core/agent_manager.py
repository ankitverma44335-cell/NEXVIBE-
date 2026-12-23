"""Agent registry and lifecycle manager for ULTRON BOSS."""
from __future__ import annotations

from pathlib import Path

from agents.base_agent import BaseAgent
from agents.coding_agent import CodingAgent
from agents.file_agent import FileManagementAgent
from agents.research_agent import ResearchAgent
from agents.security_agent import SecurityAgent
from agents.system_agent import SystemControlAgent
from agents.voice_agent import VoiceAgent
from core.models import AgentStatus
from core.permission_manager import PermissionManager
from database.db import UltronDatabase


class AgentManager:
    """Maintains all registered specialist agents and supports dynamic expansion."""

    def __init__(
        self,
        permission_manager: PermissionManager | None = None,
        db: UltronDatabase | None = None,
        workspace_dir: Path | None = None,
    ) -> None:
        self._agents: dict[str, BaseAgent] = {}
        self._permission_manager = permission_manager or PermissionManager()
        self._db = db
        self._workspace_dir = workspace_dir
        self._register_defaults()

    def _register_defaults(self) -> None:
        coding_dir = (self._workspace_dir / "projects") if self._workspace_dir else None
        files_dir = (self._workspace_dir / "files") if self._workspace_dir else None
        notes_dir = (self._workspace_dir / "research") if self._workspace_dir else None

        for agent in (
            CodingAgent(workspace_dir=coding_dir),
            VoiceAgent(),
            SystemControlAgent(execute_live=False),
            ResearchAgent(notes_dir=notes_dir),
            FileManagementAgent(root_dir=files_dir),
            SecurityAgent(permission_manager=self._permission_manager, db=self._db),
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

    def reset_all_status(self) -> None:
        for agent in self._agents.values():
            agent.status = AgentStatus.IDLE

    def get_status_summary(self) -> dict[str, str]:
        return {name: agent.status.value for name, agent in self._agents.items()}
