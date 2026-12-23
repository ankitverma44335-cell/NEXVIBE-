"""Specialist File Management Agent with safe sandbox root and delete protection."""
from __future__ import annotations

import re
from pathlib import Path

from agents.base_agent import BaseAgent
from config import BASE_DIR
from core.models import AgentResult, AgentStatus, RiskLevel, TaskRequest

_BLOCKED_FILENAMES = {".env", "id_rsa", "credentials.json", "secrets.json"}
_MAX_READ_BYTES = 16_384  # Keep memory usage tiny on 4 GB RAM.


class FileManagementAgent(BaseAgent):
    """Creates, lists, searches, and reads files safely inside a permitted root."""

    name = "file"
    display_name = "File Management Agent"
    description = "Creates, reads, searches, and organizes files with delete protection."
    phase_ready = 2

    def __init__(self, root_dir: Path | None = None) -> None:
        super().__init__()
        self.root_dir = (root_dir or (BASE_DIR / "workspace" / "files")).resolve()

    def _resolve_safe(self, raw_path: str) -> Path | None:
        self.root_dir.mkdir(parents=True, exist_ok=True)
        candidate = (self.root_dir / raw_path.strip()).resolve()
        try:
            candidate.relative_to(self.root_dir)
        except ValueError:
            return None
        return candidate

    def _is_blocked_secret(self, path: Path) -> bool:
        return path.name.lower() in _BLOCKED_FILENAMES or path.name.lower().endswith(".pem")

    def handle(self, task: TaskRequest) -> AgentResult:
        self.status = AgentStatus.WORKING
        text = task.text.strip()
        lowered = text.lower()
        try:
            # Never permanently delete without explicit approval.
            if any(w in lowered for w in ("delete ", "remove ", "erase ")):
                self.last_task_summary = "Blocked delete (approval needed)"
                return AgentResult(
                    agent_name=self.name,
                    success=False,
                    message=(
                        "[File Management Agent] Permanent file deletion requires explicit user confirmation "
                        "and is blocked in automatic mode."
                    ),
                    task_id=task.task_id,
                    requires_approval=True,
                    risk_level=RiskLevel.HIGH,
                )

            # List files
            if any(p in lowered for p in ("list file", "show file", "list folder")):
                self.root_dir.mkdir(parents=True, exist_ok=True)
                files = sorted(str(p.relative_to(self.root_dir)) for p in self.root_dir.rglob("*") if p.is_file())
                msg = (
                    f"[File Management Agent] Files in '{self.root_dir.name}':\n"
                    + ("\n".join(f"• {f}" for f in files[:30]) if files else "• (empty)")
                )
                self.last_task_summary = f"Listed {len(files)} file(s)"
                return AgentResult(agent_name=self.name, success=True, message=msg, task_id=task.task_id)

            # Create file: "create file notes.txt with Hello world" or "create file notes.txt"
            create_match = re.match(
                r"^create\s+file\s+([^\s]+)(?:\s+with\s+(.+))?$", text, flags=re.IGNORECASE
            )
            if create_match:
                raw_name = create_match.group(1)
                content = create_match.group(2) or ""
                target = self._resolve_safe(raw_name)
                if target is None or self._is_blocked_secret(target):
                    self.last_task_summary = "Blocked unsafe path"
                    return AgentResult(
                        agent_name=self.name,
                        success=False,
                        message="[File Management Agent] Blocked: unsafe path or protected filename.",
                        task_id=task.task_id,
                        risk_level=RiskLevel.BLOCKED,
                    )
                if target.exists():
                    return AgentResult(
                        agent_name=self.name,
                        success=False,
                        message=f"[File Management Agent] '{raw_name}' already exists. Approval required to overwrite.",
                        task_id=task.task_id,
                        requires_approval=True,
                        risk_level=RiskLevel.MEDIUM,
                    )
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
                self.last_task_summary = f"Created {raw_name}"
                return AgentResult(
                    agent_name=self.name,
                    success=True,
                    message=f"[File Management Agent] Created '{target.relative_to(self.root_dir)}' ({len(content)} chars).",
                    task_id=task.task_id,
                    data={"path": str(target)},
                )

            # Read file: "read file notes.txt"
            read_match = re.match(r"^read\s+file\s+([^\s]+)$", text, flags=re.IGNORECASE)
            if read_match:
                raw_name = read_match.group(1)
                target = self._resolve_safe(raw_name)
                if target is None or self._is_blocked_secret(target):
                    return AgentResult(
                        agent_name=self.name,
                        success=False,
                        message="[File Management Agent] Blocked: unsafe path or protected secret file.",
                        task_id=task.task_id,
                        risk_level=RiskLevel.BLOCKED,
                    )
                if not target.exists() or not target.is_file():
                    return AgentResult(
                        agent_name=self.name,
                        success=False,
                        message=f"[File Management Agent] File not found: '{raw_name}'.",
                        task_id=task.task_id,
                    )
                data = target.read_text(encoding="utf-8", errors="replace")[:_MAX_READ_BYTES]
                self.last_task_summary = f"Read {raw_name}"
                return AgentResult(
                    agent_name=self.name,
                    success=True,
                    message=f"[File Management Agent] Contents of '{raw_name}':\n{data}",
                    task_id=task.task_id,
                )

            # Search/find file: "find file report"
            find_match = re.match(r"^(?:find|search)\s+file\s+(.+)$", text, flags=re.IGNORECASE)
            if find_match:
                query = find_match.group(1).strip().lower()
                self.root_dir.mkdir(parents=True, exist_ok=True)
                matches = sorted(
                    str(p.relative_to(self.root_dir))
                    for p in self.root_dir.rglob("*")
                    if p.is_file() and query in p.name.lower()
                )
                msg = (
                    f"[File Management Agent] Matches for '{query}':\n"
                    + ("\n".join(f"• {m}" for m in matches[:25]) if matches else "• No matching files found.")
                )
                self.last_task_summary = f"Found {len(matches)} match(es)"
                return AgentResult(agent_name=self.name, success=True, message=msg, task_id=task.task_id)

            msg = (
                f"[File Management Agent — Ready] Workspace: {self.root_dir}\n"
                "Try these Phase 2 commands:\n"
                "• create file notes.txt with Hello ULTRON\n"
                "• read file notes.txt\n"
                "• find file notes\n"
                "• list files"
            )
            self.last_task_summary = "Ready for file ops"
            return AgentResult(agent_name=self.name, success=True, message=msg, task_id=task.task_id)
        finally:
            self.status = AgentStatus.IDLE
