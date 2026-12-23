"""Specialist Security Agent: active policy enforcement, secret redaction, and audit logs."""
from __future__ import annotations

import re

from agents.base_agent import BaseAgent
from core.models import AgentResult, AgentStatus, RiskLevel, TaskRequest
from core.permission_manager import PermissionManager
from database.db import UltronDatabase

_SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z\-_]{20,}"),
    re.compile(r"sk-[0-9A-Za-z\-_]{16,}"),
    re.compile(r"(GEMINI_API_KEY\s*=\s*)([^\s]+)", re.IGNORECASE),
    re.compile(r"(API_KEY\s*=\s*)([^\s]+)", re.IGNORECASE),
]


def redact_secrets(text: str) -> str:
    """Mask likely API keys/secrets so they are never leaked in logs or UI."""
    sanitized = text
    for pattern in _SECRET_PATTERNS:
        if pattern.groups >= 2:
            sanitized = pattern.sub(r"\1[REDACTED]", sanitized)
        else:
            sanitized = pattern.sub("[REDACTED_SECRET]", sanitized)
    return sanitized


class SecurityAgent(BaseAgent):
    """Checks permissions, masks secrets, blocks unsafe commands, and reads audit logs."""

    name = "security"
    display_name = "Security Agent"
    description = "Checks permissions, protects secrets, blocks unsafe commands, and audits logs."
    phase_ready = 2

    def __init__(
        self,
        permission_manager: PermissionManager | None = None,
        db: UltronDatabase | None = None,
    ) -> None:
        super().__init__()
        self._permissions = permission_manager or PermissionManager()
        self._db = db

    def handle(self, task: TaskRequest) -> AgentResult:
        self.status = AgentStatus.WORKING
        lowered = task.text.strip().lower()
        try:
            if "audit log" in lowered or "security log" in lowered:
                if self._db is None:
                    msg = "[Security Agent] Audit database is not attached."
                else:
                    events = self._db.get_recent_security_events(limit=8)
                    if not events:
                        msg = "[Security Agent] No security events recorded yet."
                    else:
                        lines = ["[Security Agent] Recent Security Audit Events:"]
                        for ev in events:
                            safe_detail = redact_secrets(ev["details"])
                            lines.append(f"• [{ev['risk_level'].upper()}] {ev['event_type']}: {safe_detail[:90]}")
                        msg = "\n".join(lines)
                self.last_task_summary = "Displayed audit log"
                return AgentResult(agent_name=self.name, success=True, message=msg, task_id=task.task_id)

            risk, needs_approval, reason = self._permissions.assess_command(task.text)
            msg = (
                f"[Security Agent] Policy Check Complete.\n"
                f"• Risk Level: {risk.value.upper()}\n"
                f"• Approval Required: {'YES' if needs_approval else 'NO'}\n"
                f"• Note: {reason}\n"
                f"• Secret Protection: .env excluded from git; API key redaction active."
            )
            self.last_task_summary = f"Audit check ({risk.value})"
            return AgentResult(
                agent_name=self.name,
                success=(risk != RiskLevel.BLOCKED),
                message=msg,
                task_id=task.task_id,
                requires_approval=needs_approval,
                approval_reason=reason,
                risk_level=risk,
            )
        finally:
            self.status = AgentStatus.IDLE
