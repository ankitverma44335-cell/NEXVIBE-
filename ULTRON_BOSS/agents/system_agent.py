"""Specialist System Control Agent with strict allow-lists and safe dry-run mode."""
from __future__ import annotations

import platform

from agents.base_agent import BaseAgent
from core.models import AgentResult, AgentStatus, RiskLevel, TaskRequest

ALLOWED_WINDOWS_APPS: dict[str, str] = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "calc": "calc.exe",
    "paint": "mspaint.exe",
    "explorer": "explorer.exe",
    "file explorer": "explorer.exe",
}

ALLOWED_WEBSITES: dict[str, str] = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "github": "https://github.com",
    "wikipedia": "https://www.wikipedia.org",
}


class SystemControlAgent(BaseAgent):
    """Validates app/website launch requests against allow-lists (dry-run until Phase 6)."""

    name = "system"
    display_name = "System Control Agent"
    description = "Launches approved apps/websites and manages permitted Windows functions."
    phase_ready = 6

    def __init__(self, execute_live: bool = False) -> None:
        super().__init__()
        self.execute_live = execute_live  # Kept False until Phase 6 approval flow.

    def handle(self, task: TaskRequest) -> AgentResult:
        self.status = AgentStatus.WORKING
        lowered = task.text.strip().lower()
        try:
            for app_key, exe in ALLOWED_WINDOWS_APPS.items():
                if app_key in lowered:
                    mode_note = (
                        "Dry-run preview (live Windows launch activates in Phase 6)."
                        if not self.execute_live
                        else f"Would launch {exe}"
                    )
                    msg = (
                        f"[System Control Agent] Allow-listed app matched: '{app_key}' -> `{exe}`\n"
                        f"• OS: {platform.system()} {platform.release()}\n"
                        f"• Mode: {mode_note}\n"
                        "• No external process was executed."
                    )
                    self.last_task_summary = f"Validated app: {app_key}"
                    return AgentResult(
                        agent_name=self.name,
                        success=True,
                        message=msg,
                        task_id=task.task_id,
                        risk_level=RiskLevel.LOW,
                        data={"target": exe, "type": "app", "executed": False},
                    )

            for site_key, url in ALLOWED_WEBSITES.items():
                if site_key in lowered:
                    msg = (
                        f"[System Control Agent] Allow-listed website matched: '{site_key}' -> {url}\n"
                        "• Mode: Dry-run preview (live browser launch activates in Phase 6).\n"
                        "• No browser window was opened."
                    )
                    self.last_task_summary = f"Validated site: {site_key}"
                    return AgentResult(
                        agent_name=self.name,
                        success=True,
                        message=msg,
                        task_id=task.task_id,
                        risk_level=RiskLevel.LOW,
                        data={"target": url, "type": "website", "executed": False},
                    )

            msg = (
                f"[System Control Agent] Request '{task.text}' is not in the approved app/website allow-list.\n"
                f"• Permitted apps: {', '.join(sorted(ALLOWED_WINDOWS_APPS))}\n"
                f"• Permitted sites: {', '.join(sorted(ALLOWED_WEBSITES))}\n"
                "• Arbitrary shell commands are blocked for your safety."
            )
            self.last_task_summary = "Not in allow-list"
            return AgentResult(
                agent_name=self.name,
                success=False,
                message=msg,
                task_id=task.task_id,
                risk_level=RiskLevel.MEDIUM,
            )
        finally:
            self.status = AgentStatus.IDLE
