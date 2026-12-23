"""Shared data models for multi-agent communication inside ULTRON BOSS."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    BLOCKED = "blocked"


class AgentStatus(str, Enum):
    IDLE = "idle"
    WORKING = "working"
    WAITING_APPROVAL = "waiting_approval"
    OFFLINE = "offline"
    ERROR = "error"


@dataclass
class TaskRequest:
    """Normalized user command routed by ULTRON BOSS."""

    text: str
    task_id: str = field(default_factory=lambda: uuid4().hex[:8])
    source: str = "text"  # text | voice
    target_agent: str = "master"
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class AgentResult:
    """Structured result returned by any specialist agent."""

    agent_name: str
    success: bool
    message: str
    task_id: str = ""
    requires_approval: bool = False
    approval_reason: str = ""
    risk_level: RiskLevel = RiskLevel.LOW
    data: dict[str, Any] = field(default_factory=dict)
    completed_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class ChatMessage:
    """Single message entry displayed in the desktop chat panel."""

    sender: str  # "USER" | "ULTRON BOSS" | agent name
    text: str
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))
    agent_tag: str = ""
    is_error: bool = False
