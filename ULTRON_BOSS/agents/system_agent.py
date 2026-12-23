"""Specialist System Control Agent with strict allow-lists and safe Windows 11 launch support."""
from __future__ import annotations

import platform
import subprocess
import webbrowser

from agents.base_agent import BaseAgent
from core.models import AgentResult, AgentStatus, RiskLevel, TaskRequest
from core.system_monitor import get_memory_summary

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
    """Validates app/website launch requests against strict allow-lists (no shell=True)."""

    name = "system"
    display_name = "System Control Agent"
    description = "Launches approved apps/websites and monitors Windows system RAM safely."
    phase_ready = 6

    def __init__(self, execute_live: bool = False) -> None:
        super().__init__()
        self.execute_live = execute_live

    def _safe_launch_app(self, exe: str) -> tuple[bool, str]:
        if not self.execute_live:
            return False, "Dry-run preview (enable live launch in Windows 11 settings)."
        if platform.system() != "Windows":
            return False, f"Live Windows app '{exe}' skipped on {platform.system()}."
        try:
            subprocess.Popen([exe], shell=False)
            return True, f"Launched `{exe}` safely."
        except Exception as exc:
            return False, f"Failed to launch `{exe}`: {exc}"

    def _safe_open_url(self, url: str) -> tuple[bool, str]:
        if not self.execute_live:
            return False, "Dry-run preview (enable live launch in Windows 11 settings)."
        try:
            opened = webbrowser.open(url)
            return opened, f"Opened {url} in default browser." if opened else f"Browser declined to open {url}."
        except Exception as exc:
            return False, f"Failed to open URL: {exc}"

    def handle(self, task: TaskRequest) -> AgentResult:
        self.status = AgentStatus.WORKING
        lowered = task.text.strip().lower()
        try:
            if any(k in lowered for k in ("ram", "memory", "system info")):
                mem = get_memory_summary()
                msg = (
                    f"[System Control Agent] Memory Telemetry ({mem['source']}):\n"
                    f"• Total RAM: {mem['total_mb']} MB\n"
                    f"• Available: {mem['available_mb']} MB\n"
                    f"• Used: {mem['percent_used']}%"
                )
                self.last_task_summary = f"RAM {mem['percent_used']}% used"
                return AgentResult(agent_name=self.name, success=True, message=msg, task_id=task.task_id, data=mem)

            for app_key, exe in ALLOWED_WINDOWS_APPS.items():
                if app_key in lowered:
                    executed, note = self._safe_launch_app(exe)
                    msg = (
                        f"[System Control Agent] Allow-listed app matched: '{app_key}' -> `{exe}`\n"
                        f"• OS: {platform.system()} {platform.release()}\n"
                        f"• Status: {note}"
                    )
                    self.last_task_summary = f"{'Launched' if executed else 'Validated'} app: {app_key}"
                    return AgentResult(
                        agent_name=self.name,
                        success=True,
                        message=msg,
                        task_id=task.task_id,
                        risk_level=RiskLevel.LOW,
                        data={"target": exe, "type": "app", "executed": executed},
                    )

            for site_key, url in ALLOWED_WEBSITES.items():
                if site_key in lowered:
                    executed, note = self._safe_open_url(url)
                    msg = (
                        f"[System Control Agent] Allow-listed website matched: '{site_key}' -> {url}\n"
                        f"• Status: {note}"
                    )
                    self.last_task_summary = f"{'Opened' if executed else 'Validated'} site: {site_key}"
                    return AgentResult(
                        agent_name=self.name,
                        success=True,
                        message=msg,
                        task_id=task.task_id,
                        risk_level=RiskLevel.LOW,
                        data={"target": url, "type": "website", "executed": executed},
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
