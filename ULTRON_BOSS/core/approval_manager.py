"""Pending approval queue so the Supreme Boss explicitly approves or denies sensitive actions."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4

from core.models import RiskLevel


@dataclass
class PendingApproval:
    """Single high-risk action awaiting explicit Boss approval."""

    approval_id: str
    task_id: str
    command: str
    agent_name: str
    risk_level: RiskLevel
    reason: str
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class ApprovalManager:
    """In-memory queue of high-risk requests; BLOCKED commands can never enter."""

    def __init__(self) -> None:
        self._pending: dict[str, PendingApproval] = {}

    def create_request(
        self,
        task_id: str,
        command: str,
        agent_name: str,
        risk_level: RiskLevel,
        reason: str,
    ) -> PendingApproval | None:
        """Queue a HIGH/MEDIUM risk request. Returns None for BLOCKED commands."""
        if risk_level == RiskLevel.BLOCKED:
            return None
        approval_id = uuid4().hex[:6].upper()
        req = PendingApproval(
            approval_id=approval_id,
            task_id=task_id,
            command=command,
            agent_name=agent_name,
            risk_level=risk_level,
            reason=reason,
        )
        self._pending[approval_id] = req
        return req

    def list_pending(self) -> list[PendingApproval]:
        return list(self._pending.values())

    def get(self, approval_id: str) -> PendingApproval | None:
        return self._pending.get(approval_id.strip().upper())

    def resolve(self, approval_id: str) -> PendingApproval | None:
        """Pop and return a pending request when approved or denied."""
        return self._pending.pop(approval_id.strip().upper(), None)

    def clear(self) -> None:
        self._pending.clear()
