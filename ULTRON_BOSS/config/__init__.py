"""Application configuration loaded from environment and optional local .env file."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
LOGS_DIR = BASE_DIR / "logs"
DB_DIR = BASE_DIR / "database"
DB_PATH = DB_DIR / "ultron_history.db"
ENV_PATH = BASE_DIR / ".env"
