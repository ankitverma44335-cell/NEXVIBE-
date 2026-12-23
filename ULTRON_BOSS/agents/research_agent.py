"""Specialist Research Agent with pluggable search provider and zero-hallucination policy."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

from agents.base_agent import BaseAgent
from config import BASE_DIR
from core.models import AgentResult, AgentStatus, TaskRequest


@dataclass
class SearchHit:
    title: str
    url: str
    snippet: str


class SearchProvider(ABC):
    """Interface for approved search providers (never invents results)."""

    name: str = "none"

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True only when an approved search provider is active."""

    @abstractmethod
    def search(self, query: str, max_results: int = 3) -> list[SearchHit]:
        """Return verified search results with real source URLs."""


class NoSearchProvider(SearchProvider):
    """Default offline provider: never fabricates links or facts."""

    name = "offline-none"

    def is_configured(self) -> bool:
        return False

    def search(self, query: str, max_results: int = 3) -> list[SearchHit]:
        return []


class ResearchAgent(BaseAgent):
    """Searches approved providers, organizes local notes, and cites real sources only."""

    name = "research"
    display_name = "Research Agent"
    description = "Searches approved providers, summarizes findings, and cites source links."
    phase_ready = 2

    def __init__(
        self,
        search_provider: SearchProvider | None = None,
        notes_dir: Path | None = None,
    ) -> None:
        super().__init__()
        self.search_provider = search_provider or NoSearchProvider()
        self.notes_dir = (notes_dir or (BASE_DIR / "workspace" / "research")).resolve()

    def _search_local_notes(self, query: str) -> list[str]:
        if not self.notes_dir.exists():
            return []
        q = query.lower()
        hits: list[str] = []
        for path in sorted(self.notes_dir.glob("*.txt")):
            text = path.read_text(encoding="utf-8", errors="replace")
            if q in path.name.lower() or q in text.lower():
                first_line = text.splitlines()[0][:80] if text.splitlines() else "(empty)"
                hits.append(f"• {path.name}: {first_line}")
        return hits

    def handle(self, task: TaskRequest) -> AgentResult:
        self.status = AgentStatus.WORKING
        query = task.text.strip()
        try:
            for prefix in ("search ", "research ", "look up ", "google "):
                if query.lower().startswith(prefix):
                    query = query[len(prefix):].strip()
                    break

            if not query:
                self.last_task_summary = "Empty query"
                return AgentResult(
                    agent_name=self.name,
                    success=False,
                    message="[Research Agent] Please provide a search topic or question.",
                    task_id=task.task_id,
                )

            if self.search_provider.is_configured():
                hits = self.search_provider.search(query)
                if not hits:
                    msg = f"[Research Agent ({self.search_provider.name})] No verified results found for '{query}'."
                else:
                    lines = [f"[Research Agent ({self.search_provider.name})] Findings for '{query}':"]
                    for h in hits:
                        lines.append(f"• {h.title}\n  {h.snippet}\n  Source: {h.url}")
                    msg = "\n".join(lines)
                self.last_task_summary = f"Searched '{query[:18]}' ({len(hits)} hits)"
                return AgentResult(
                    agent_name=self.name,
                    success=True,
                    message=msg,
                    task_id=task.task_id,
                    data={"hits": len(hits)},
                )

            local_hits = self._search_local_notes(query)
            if local_hits:
                msg = (
                    f"[Research Agent — Local Notes] No online search provider configured, "
                    f"but found {len(local_hits)} local note(s) for '{query}':\n"
                    + "\n".join(local_hits)
                )
            else:
                msg = (
                    f"[Research Agent — No Search Provider Configured] Query received: '{query}'.\n"
                    "Per policy, I never invent search results or source links. "
                    "Configure an approved free search provider in Phase 5, or save `.txt` notes in "
                    f"'{self.notes_dir}' for offline search."
                )
            self.last_task_summary = "Offline (no web provider)"
            return AgentResult(agent_name=self.name, success=True, message=msg, task_id=task.task_id)
        finally:
            self.status = AgentStatus.IDLE
