"""Lightweight zero-dependency configuration loader for ULTRON BOSS."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from config import DB_PATH, ENV_PATH, LOGS_DIR


def _load_dotenv_file(env_path: Path) -> None:
    """Parse a simple KEY=VALUE .env file without requiring python-dotenv."""
    if not env_path.exists():
        return
    try:
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
    except OSError:
        # Non-fatal: continue with defaults if .env cannot be read.
        pass


def _as_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    app_name: str = "ULTRON BOSS"
    version: str = "0.1.0-phase1"
    log_level: str = "INFO"
    language: str = "en-IN"
    ai_provider: str = "offline"  # offline | gemini | ollama
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:1b"
    require_approval_system: bool = True
    require_approval_file_delete: bool = True
    require_approval_code_exec: bool = True
    wake_word: str = "hey ultron"
    auto_start_windows: bool = False
    db_path: Path = DB_PATH
    logs_dir: Path = LOGS_DIR

    @property
    def has_cloud_key(self) -> bool:
        return bool(self.gemini_api_key.strip())


def load_settings(env_path: Path | None = None) -> Settings:
    """Load settings from optional .env file and environment variables."""
    _load_dotenv_file(env_path or ENV_PATH)
    return Settings(
        app_name=os.getenv("ULTRON_APP_NAME", "ULTRON BOSS"),
        log_level=os.getenv("ULTRON_LOG_LEVEL", "INFO").upper(),
        language=os.getenv("ULTRON_LANGUAGE", "en-IN"),
        ai_provider=os.getenv("ULTRON_AI_PROVIDER", "offline").strip().lower(),
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip(),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").strip(),
        ollama_model=os.getenv("OLLAMA_MODEL", "llama3.2:1b").strip(),
        require_approval_system=_as_bool(os.getenv("ULTRON_REQUIRE_APPROVAL_SYSTEM"), True),
        require_approval_file_delete=_as_bool(os.getenv("ULTRON_REQUIRE_APPROVAL_FILE_DELETE"), True),
        require_approval_code_exec=_as_bool(os.getenv("ULTRON_REQUIRE_APPROVAL_CODE_EXEC"), True),
        wake_word=os.getenv("ULTRON_WAKE_WORD", "hey ultron").strip().lower(),
        auto_start_windows=_as_bool(os.getenv("ULTRON_AUTO_START_WINDOWS"), False),
    )
