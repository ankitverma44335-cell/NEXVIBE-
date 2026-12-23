"""Advanced task router with confidence scoring and English + Hinglish support."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RouteDecision:
    """Structured routing output explaining why an agent was chosen."""

    agent_name: str
    confidence: float
    reason: str
    matched_term: str = ""


_BUILTIN_MASTER = {
    "status", "agents", "history", "help", "clear", "commands", "approvals", "startup status",
}

_PREFIX_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("research", ("search ", "look up ", "research ", "google ", "summarize ", "khojo ", "dhundho info ")),
    ("system", ("open ", "launch ", "start ", "kholo ", "chalao ")),
    ("file", ("find file", "create file", "read file", "list file", "show file", "delete file", "rename ", "move ", "organize ", "file banao", "file dhundho")),
    ("coding", ("create script", "create a script", "list projects", "show projects", "code likho", "python banao")),
    ("voice", ("listen ", "speak ", "hey ultron", "sun ", "bol ")),
]

_KEYWORD_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("security", ("security", "audit", "permission", "password", "secret", "api key", "block", "safe", "suraksha")),
    ("coding", ("code", "python", "script", "bug", "debug", "program", "function", "calculator app", "pytest", "unittest", "html", "javascript", "coding")),
    ("system", ("notepad", "calculator", "chrome", "browser", "windows", "volume", "brightness", "youtube", "kholo", "chalao", "ram", "memory")),
    ("file", ("file", "folder", "directory", "rename", "move ", "organize", "banao")),
    ("research", ("search", "research", "google", "look up", "find info", "summarize", "news", "khojo")),
    ("voice", ("voice", "listen", "speak", "mic", "microphone", "wake word", "hey ultron", "hindi", "tts", "stt", "awaaz")),
]


class TaskRouter:
    """Classifies user text into the appropriate specialist agent with confidence."""

    def decide(self, text: str) -> RouteDecision:
        lowered = text.strip().lower()
        if not lowered:
            return RouteDecision("master", 1.0, "Empty input handled by Master Agent.")

        if lowered in _BUILTIN_MASTER or lowered.startswith(("approve ", "deny ")):
            return RouteDecision("master", 1.0, "Built-in Master command.", lowered.split()[0])

        for agent_name, prefixes in _PREFIX_RULES:
            for prefix in prefixes:
                if lowered.startswith(prefix):
                    return RouteDecision(agent_name, 0.95, f"Matched action prefix '{prefix.strip()}'.", prefix.strip())

        # Score keyword matches across all agents so multi-word intent wins cleanly.
        best_agent = "master"
        best_hits = 0
        best_term = ""
        for agent_name, keywords in _KEYWORD_RULES:
            matched = [kw for kw in keywords if kw in lowered]
            if len(matched) > best_hits:
                best_hits = len(matched)
                best_agent = agent_name
                best_term = matched[0]

        if best_hits > 0:
            confidence = min(0.90, 0.65 + (best_hits - 1) * 0.12)
            return RouteDecision(best_agent, confidence, f"Matched {best_hits} keyword(s).", best_term)

        return RouteDecision("master", 0.50, "No specialist rule matched; handled by Master AI.")

    def route(self, text: str) -> str:
        """Backward-compatible helper returning only the chosen agent name."""
        return self.decide(text).agent_name
