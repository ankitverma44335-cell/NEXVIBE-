"""Security and permission gate checked before sensitive or system actions."""
from __future__ import annotations

import re

from core.models import RiskLevel

# Patterns strictly blocked regardless of caller.
_BLOCKED_PATTERNS = [
    re.compile(r"\bformat\s+[a-z]:", re.IGNORECASE),
    re.compile(r"\brm\s+-rf\s+/\b", re.IGNORECASE),
    re.compile(r"\bdel\s+/[sfq].*c:\\windows", re.IGNORECASE),
    re.compile(r"\breg\s+delete\s+hklm", re.IGNORECASE),
    re.compile(r"\bshutdown\b", re.IGNORECASE),
    re.compile(r"\bpowershell.*-enc", re.IGNORECASE),
    re.compile(r"\bdrop\s+table\b", re.IGNORECASE),
]

_HIGH_RISK_KEYWORDS = (
    "delete",
    "remove",
    "erase",
    "uninstall",
    "install ",
    "registry",
    "password",
    "credential",
    "api key",
    "secret",
    "execute",
    "run command",
)


class PermissionManager:
    """Evaluates whether an action is safe, requires confirmation, or is blocked."""

    def assess_command(self, text: str) -> tuple[RiskLevel, bool, str]:
        """Return (risk_level, requires_approval, reason)."""
        cleaned = text.strip()
        for pattern in _BLOCKED_PATTERNS:
            if pattern.search(cleaned):
                return (
                    RiskLevel.BLOCKED,
                    True,
                    "Blocked by ULTRON Security Policy: potentially destructive command.",
                )

        lowered = cleaned.lower()
        for keyword in _HIGH_RISK_KEYWORDS:
            if keyword in lowered:
                return (
                    RiskLevel.HIGH,
                    True,
                    f"Action mentions sensitive operation ('{keyword.strip()}'). Explicit user approval required.",
                )

        return (RiskLevel.LOW, False, "Permitted low-risk action.")
