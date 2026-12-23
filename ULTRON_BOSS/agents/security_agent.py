"""Specialist Security Agent (active from Phase 1 for permissions and audit logging)."""
from __future__ import annotations

from agents.base_agent import BaseAgent
from core.models import AgentResult, AgentStatus, RiskLevel, TaskRequest
from core.permission_manager import PermissionManager


class SecurityAgent(BaseAgent):
    name = "security"
    display_name = "Security Agent"
    description = "Checks permissions, protects secrets, blocks unsafe commands, and audits logs."
    phase_ready = 1

    def __init__(self, permission_manager: PermissionManager | None = None) -> None:
        super().__init__()
        self._permissions = permission_manager or PermissionManager()

    def handle(self, task: TaskRequest) -> AgentResult:
        self.status = AgentStatus.WORKING
        risk, needs_approval, reason = self._permissions.assess_command(task.text)
        msg = (
            f"[Security Agent] Policy Check Complete.\n"
            f"• Risk Level: {risk.value.upper()}\n"
            f"• Approval Required: {'YES' if needs_approval else 'NO'}\n"
            f"• Note: {reason}\n"
            f"• Secret Protection: .env is excluded from git & never exposed in UI."
        )
        self.last_task_summary = f"Audit check ({risk.value})"
        self.status = AgentStatus.IDLE
        return AgentResult(
            agent_name=self.name,
            success=(risk != RiskLevel.BLOCKED),
            message=msg,
            task_id=task.task_id,
            requires_approval=needs_approval,
            approval_reason=reason,
            risk_level=risk,
        )
