"""Lightweight local SQLite database for task history and security audit logs."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class UltronDatabase:
    """Thread-safe minimal SQLite wrapper using Python's built-in sqlite3."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=5.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS task_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT NOT NULL,
                    user_command TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    response TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS security_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    risk_level TEXT NOT NULL,
                    details TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def record_task(
        self,
        task_id: str,
        user_command: str,
        agent_name: str,
        status: str,
        response: str,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO task_history (task_id, user_command, agent_name, status, response, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (task_id, user_command, agent_name, status, response, now),
            )
            conn.commit()

    def log_security_event(self, event_type: str, risk_level: str, details: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO security_log (event_type, risk_level, details, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (event_type, risk_level, details, now),
            )
            conn.commit()

    def get_recent_tasks(self, limit: int = 20) -> list[dict[str, str]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT task_id, user_command, agent_name, status, response, created_at
                FROM task_history
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_recent_security_events(self, limit: int = 10) -> list[dict[str, str]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT event_type, risk_level, details, created_at
                FROM security_log
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def search_tasks(
        self,
        query: str = "",
        agent_filter: str = "ALL",
        limit: int = 50,
    ) -> list[dict[str, str]]:
        clauses: list[str] = []
        params: list[object] = []

        if query.strip():
            like = f"%{query.strip()}%"
            clauses.append("(user_command LIKE ? OR response LIKE ?)")
            params.extend([like, like])

        if agent_filter and agent_filter.upper() != "ALL":
            clauses.append("agent_name = ?")
            params.append(agent_filter.lower())

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)

        with self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT task_id, user_command, agent_name, status, response, created_at
                FROM task_history
                {where_sql}
                ORDER BY id DESC
                LIMIT ?
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]

    def get_task_stats(self) -> dict[str, int]:
        with self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM task_history").fetchone()[0]
            rows = conn.execute(
                "SELECT status, COUNT(*) AS cnt FROM task_history GROUP BY status"
            ).fetchall()
        stats = {"total": int(total), "completed": 0, "blocked": 0, "waiting_approval": 0, "denied": 0}
        for row in rows:
            stats[str(row["status"])] = int(row["cnt"])
        return stats
