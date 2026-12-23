"""Lightweight deterministic task router mapping user intent to specialist agents."""
from __future__ import annotations

_PREFIX_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("research", ("search ", "look up ", "research ", "google ", "summarize ")),
    ("system", ("open ", "launch ", "start ")),
    ("file", ("find file", "create file", "read file", "list file", "show file", "delete file", "rename ", "move ", "organize ")),
    ("coding", ("create script", "create a script", "list projects", "show projects")),
    ("voice", ("listen ", "speak ", "hey ultron")),
]

_ROUTE_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("security", ("security", "audit", "permission", "password", "secret", "api key", "block", "safe")),
    ("coding", ("code", "python", "script", "bug", "debug", "program", "function", "calculator app", "pytest", "unittest", "html", "javascript")),
    ("system", ("notepad", "calculator", "chrome", "browser", "windows", "volume", "brightness")),
    ("file", ("file", "folder", "directory", "rename", "move ", "organize")),
    ("research", ("search ", "research", "google", "look up", "find info", "summarize", "news")),
    ("voice", ("voice", "listen", "speak", "mic", "microphone", "wake word", "hey ultron", "hindi", "tts", "stt")),
]


class TaskRouter:
    """Classifies user text into the appropriate specialist agent or 'master'."""

    def route(self, text: str) -> str:
        lowered = text.strip().lower()
        if lowered in {"status", "agents", "history", "help", "clear", "commands"}:
            return "master"

        for agent_name, prefixes in _PREFIX_RULES:
            if any(lowered.startswith(prefix) for prefix in prefixes):
                return agent_name

        for agent_name, keywords in _ROUTE_RULES:
            if any(keyword in lowered for keyword in keywords):
                return agent_name
        return "master"
