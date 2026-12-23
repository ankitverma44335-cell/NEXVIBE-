"""Phase 7 opt-in Windows 11 startup manager (never enabled automatically)."""
from __future__ import annotations

import os
import platform
import sys
from pathlib import Path

from config import BASE_DIR


def _default_windows_startup_dir() -> Path | None:
    appdata = os.getenv("APPDATA")
    if not appdata:
        return None
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


class StartupManager:
    """Safely creates/removes a user-level Windows startup launcher ONLY on explicit opt-in."""

    LAUNCHER_NAME = "ULTRON_BOSS_Launcher.bat"

    def __init__(self, startup_dir: Path | None = None, entry_script: Path | None = None) -> None:
        self._startup_dir = startup_dir or _default_windows_startup_dir()
        self._entry_script = entry_script or (BASE_DIR / "main.py")

    @property
    def launcher_path(self) -> Path | None:
        if self._startup_dir is None:
            return None
        return self._startup_dir / self.LAUNCHER_NAME

    def is_enabled(self) -> bool:
        path = self.launcher_path
        return path is not None and path.exists()

    def enable(self, user_confirmed: bool = False) -> tuple[bool, str]:
        if not user_confirmed:
            return (
                False,
                "Windows startup requires explicit user confirmation (never enabled automatically).",
            )
        if self._startup_dir is None:
            return (
                False,
                f"Startup directory not available on {platform.system()}. Use Windows 11 to enable auto-start.",
            )
        self._startup_dir.mkdir(parents=True, exist_ok=True)
        path = self.launcher_path
        assert path is not None
        content = f'@echo off\nstart "" "{sys.executable}" "{self._entry_script}"\n'
        path.write_text(content, encoding="utf-8")
        return True, f"Windows startup enabled: {path}"

    def disable(self) -> tuple[bool, str]:
        path = self.launcher_path
        if path is not None and path.exists():
            path.unlink()
            return True, "Windows startup disabled and launcher removed."
        return True, "Windows startup was already disabled."

    def status_message(self) -> str:
        return "ENABLED (opt-in)" if self.is_enabled() else "DISABLED (default)"
