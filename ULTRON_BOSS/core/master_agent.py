"""ULTRON BOSS — Central Master AI orchestrating specialist agents, permissions, and history."""
from __future__ import annotations

import logging
import platform
import threading
from datetime import datetime, timezone

from config.settings import Settings, load_settings
from core.agent_manager import AgentManager
from core.approval_manager import ApprovalManager
from core.llm_provider import AIProvider, build_ai_provider
from core.models import AgentResult, RiskLevel, TaskRequest
from core.permission_manager import PermissionManager
from core.startup_manager import StartupManager
from core.system_monitor import get_memory_summary
from core.task_router import TaskRouter
from database.db import UltronDatabase


def _setup_logger(settings: Settings) -> logging.Logger:
    settings.logs_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("ultron_boss")
    if logger.handlers:
        return logger
    logger.setLevel(getattr(logging, settings.log_level, logging.INFO))
    log_file = settings.logs_dir / "ultron.log"
    handler = logging.FileHandler(log_file, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logger.addHandler(handler)
    return logger


class UltronMasterAgent:
    """Central brain of ULTRON BOSS: understands, validates, routes, logs, and replies."""

    def __init__(
        self,
        settings: Settings | None = None,
        db: UltronDatabase | None = None,
        workspace_dir=None,
    ) -> None:
        self.settings = settings or load_settings()
        self.logger = _setup_logger(self.settings)
        self.db = db or UltronDatabase(self.settings.db_path)
        self.permissions = PermissionManager()
        self.approvals = ApprovalManager()
        self.startup_manager = StartupManager()
        self.agent_manager = AgentManager(
            permission_manager=self.permissions,
            db=self.db,
            workspace_dir=workspace_dir,
        )
        self.router = TaskRouter()
        self.ai_provider: AIProvider = build_ai_provider(self.settings)
        self._cancel_event = threading.Event()
        self.started_at = datetime.now(timezone.utc).isoformat()
        self.logger.info("ULTRON BOSS %s initialized (provider=%s)", self.settings.version, self.ai_provider.name)

    def stop_current_task(self) -> None:
        """Signal any cooperative long-running task to halt."""
        self._cancel_event.set()
        self.logger.info("Stop signal issued by user.")

    def reset_stop_signal(self) -> None:
        self._cancel_event.clear()

    def get_system_snapshot(self) -> dict[str, str]:
        """Return lightweight system & brain telemetry with zero heavy dependencies."""
        mem = get_memory_summary()
        ai_status = (
            "Offline Rule Engine (Connected)"
            if self.ai_provider.name == "offline"
            else (
                f"{self.ai_provider.name.title()} (Connected)"
                if self.ai_provider.is_connected()
                else f"{self.ai_provider.name.title()} (Not Connected)"
            )
        )
        return {
            "app": f"{self.settings.app_name} v{self.settings.version}",
            "os": f"{platform.system()} {platform.release()}",
            "python": platform.python_version(),
            "ram": f"{mem['available_mb']} / {mem['total_mb']} MB free ({mem['percent_used']}% used)",
            "ai_provider": ai_status,
            "agents_count": str(len(self.agent_manager.agent_names())),
            "language": self.settings.language,
            "budget_mode": "₹0 / Local-First",
            "wake_word": f"'{self.settings.wake_word}' (Off by default)",
            "windows_startup": self.startup_manager.status_message(),
        }

    def list_agents(self) -> list[dict[str, str]]:
        return self.agent_manager.list_agents()

    def get_history(self, limit: int = 15) -> list[dict[str, str]]:
        return self.db.get_recent_tasks(limit=limit)

    def approve_request(self, approval_id: str) -> AgentResult:
        """Explicitly approve a queued HIGH-risk action (BLOCKED can never enter queue)."""
        req = self.approvals.resolve(approval_id)
        if req is None:
            return AgentResult(
                agent_name="security",
                success=False,
                message=f"[APPROVAL] No pending request found with ID '{approval_id.upper()}'.",
            )
        self.db.log_security_event("BOSS_APPROVED", req.risk_level.value, f"{req.approval_id}: {req.command}")
        agent = self.agent_manager.get(req.agent_name)
        if agent is not None:
            task = TaskRequest(
                text=req.command,
                task_id=req.task_id,
                target_agent=req.agent_name,
                metadata={"approved_by_boss": True, "approval_id": req.approval_id},
            )
            result = agent.handle(task)
            self.db.record_task(req.task_id, req.command, result.agent_name, "approved_completed" if result.success else "approved_checked", result.message)
            return AgentResult(
                agent_name=result.agent_name,
                success=True,
                message=f"[BOSS APPROVED #{req.approval_id}] Decision recorded.\n{result.message}",
                task_id=req.task_id,
                risk_level=req.risk_level,
                data={"approval_id": req.approval_id, "approved": True},
            )
        msg = f"[BOSS APPROVED #{req.approval_id}] Approved '{req.command}' (no specialist handler attached)."
        self.db.record_task(req.task_id, req.command, "security", "approved", msg)
        return AgentResult(agent_name="security", success=True, message=msg, task_id=req.task_id)

    def deny_request(self, approval_id: str) -> AgentResult:
        """Explicitly deny and cancel a queued HIGH-risk action."""
        req = self.approvals.resolve(approval_id)
        if req is None:
            return AgentResult(
                agent_name="security",
                success=False,
                message=f"[APPROVAL] No pending request found with ID '{approval_id.upper()}'.",
            )
        self.db.log_security_event("BOSS_DENIED", req.risk_level.value, f"{req.approval_id}: {req.command}")
        msg = f"[BOSS DENIED #{req.approval_id}] Cancelled '{req.command}'. No sensitive action was performed."
        self.db.record_task(req.task_id, req.command, "security", "denied", msg)
        return AgentResult(
            agent_name="security",
            success=True,
            message=msg,
            task_id=req.task_id,
            risk_level=req.risk_level,
            data={"approval_id": req.approval_id, "approved": False},
        )

    def process_command(self, text: str, source: str = "text") -> AgentResult:
        """Handle a user command end-to-end with security gating, approvals, and SQLite logging."""
        self.reset_stop_signal()
        cleaned = text.strip()
        if not cleaned:
            return AgentResult(
                agent_name="master",
                success=False,
                message="Please enter a command or message.",
            )

        lowered = cleaned.lower()

        # 0. Approval queue management commands (must bypass sensitive keyword check).
        if lowered == "approvals":
            pending = self.approvals.list_pending()
            if not pending:
                msg = "No pending approvals awaiting your decision, Boss."
            else:
                lines = ["Pending Approvals (reply 'approve <ID>' or 'deny <ID>'):"]
                for p in pending:
                    lines.append(f"• [#{p.approval_id}] ({p.risk_level.value.upper()}) → {p.command}")
                msg = "\n".join(lines)
            return AgentResult(agent_name="security", success=True, message=msg)

        if lowered.startswith("approve "):
            return self.approve_request(cleaned.split(None, 1)[1])

        if lowered.startswith("deny "):
            return self.deny_request(cleaned.split(None, 1)[1])

        task = TaskRequest(text=cleaned, source=source)

        # 1. Security Gate check on every incoming command.
        risk, needs_approval, reason = self.permissions.assess_command(cleaned)
        if risk == RiskLevel.BLOCKED:
            self.db.log_security_event("COMMAND_BLOCKED", risk.value, f"{cleaned} | {reason}")
            self.db.record_task(task.task_id, cleaned, "security", "blocked", reason)
            self.logger.warning("Blocked command [%s]: %s", task.task_id, cleaned)
            return AgentResult(
                agent_name="security",
                success=False,
                message=f"[SECURITY BLOCK] {reason}",
                task_id=task.task_id,
                requires_approval=True,
                approval_reason=reason,
                risk_level=RiskLevel.BLOCKED,
            )

        decision = self.router.decide(cleaned)
        if risk == RiskLevel.HIGH and needs_approval:
            req = self.approvals.create_request(
                task_id=task.task_id,
                command=cleaned,
                agent_name=decision.agent_name,
                risk_level=risk,
                reason=reason,
            )
            approval_id = req.approval_id if req else "N/A"
            self.db.log_security_event("APPROVAL_REQUIRED", risk.value, f"#{approval_id} {cleaned} | {reason}")
            msg = (
                f"[APPROVAL REQUIRED #{approval_id} — {risk.value.upper()}] {reason}\n"
                f"To decide: click APPROVE/DENY in popup or type 'approve {approval_id}' / 'deny {approval_id}'."
            )
            self.db.record_task(task.task_id, cleaned, "security", "waiting_approval", msg)
            return AgentResult(
                agent_name="security",
                success=False,
                message=msg,
                task_id=task.task_id,
                requires_approval=True,
                approval_reason=reason,
                risk_level=risk,
                data={"approval_id": approval_id, "target_agent": decision.agent_name},
            )

        if lowered == "startup status":
            msg = (
                f"[Windows Startup] Status: {self.startup_manager.status_message()}\n"
                "Auto-start is strictly opt-in and never enabled without explicit confirmation."
            )
            return AgentResult(agent_name="master", success=True, message=msg)

        # 2. Built-in Master commands.
        if lowered == "status":
            snap = self.get_system_snapshot()
            stats = self.db.get_task_stats()
            lines = (
                ["ULTRON BOSS System Status:"]
                + [f"• {k.replace('_', ' ').title()}: {v}" for k, v in snap.items()]
                + [f"• Tasks Logged: {stats['total']} (blocked={stats['blocked']}, waiting={stats['waiting_approval']})"]
            )
            result = AgentResult(agent_name="master", success=True, message="\n".join(lines), task_id=task.task_id)
        elif lowered == "agents":
            lines = ["Registered Specialist Agents (6):"]
            for info in self.list_agents():
                lines.append(
                    f"• {info['display_name']} [{info['status'].upper()}] ({info['phase_ready']}) — {info['description']}"
                )
            result = AgentResult(agent_name="master", success=True, message="\n".join(lines), task_id=task.task_id)
        elif lowered == "history":
            rows = self.get_history(limit=10)
            if not rows:
                msg = "No task history recorded yet."
            else:
                lines = ["Recent Task History:"]
                for r in rows:
                    lines.append(f"• [{r['agent_name'].upper()} | {r['status']}] {r['user_command']}")
                msg = "\n".join(lines)
            result = AgentResult(agent_name="master", success=True, message=msg, task_id=task.task_id)
        else:
            # 3. Route to specialist Agent or Master AI provider using RouteDecision.
            target = decision.agent_name
            task.target_agent = target
            if target != "master":
                agent = self.agent_manager.get(target)
                if agent is not None:
                    result = agent.handle(task)
                    result.data["route_confidence"] = decision.confidence
                    result.data["route_reason"] = decision.reason
                else:
                    reply = self.ai_provider.generate_reply(cleaned)
                    result = AgentResult(agent_name="master", success=True, message=reply, task_id=task.task_id)
            else:
                reply = self.ai_provider.generate_reply(cleaned)
                result = AgentResult(agent_name="master", success=True, message=reply, task_id=task.task_id)

        # 4. Persist task result honestly in SQLite.
        status_label = "completed" if result.success else "failed"
        self.db.record_task(task.task_id, cleaned, result.agent_name, status_label, result.message)
        self.logger.info(
            "Task [%s] -> agent=%s conf=%.2f status=%s",
            task.task_id, result.agent_name, decision.confidence, status_label,
        )
        return result
