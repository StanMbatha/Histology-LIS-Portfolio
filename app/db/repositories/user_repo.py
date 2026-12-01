"""
Data access for the users table.
Used by AuthService (login) and create_admin.py (account creation).
"""

from datetime import datetime, timezone, timedelta
from typing import Optional

from app.db.connection import get_connection

SAST = timezone(timedelta(hours=2))


def _now_sast() -> str:
    return datetime.now(SAST).isoformat(timespec="seconds")


class UserRepository:

    def get_by_username(self, username: str) -> Optional[dict]:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE username = ?",
                (username.strip().lower(),),
            ).fetchone()
        return dict(row) if row else None

    def get_all(self) -> list[dict]:
        """Admin-only: list every staff account, active or not."""
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT id, username, full_name, role, is_active, created_at "
                "FROM users ORDER BY full_name"
            ).fetchall()
        return [dict(r) for r in rows]

    def username_exists(self, username: str) -> bool:
        return self.get_by_username(username) is not None

    def any_users_exist(self) -> bool:
        with get_connection() as conn:
            row = conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()
        return row["n"] > 0

    def create_user(
        self,
        username: str,
        password_hash: str,
        full_name: str,
        role: str,
    ) -> int:
        """Returns the new user's id."""
        with get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO users (username, password_hash, full_name, role, is_active, created_at)
                VALUES (?, ?, ?, ?, 1, ?)
                """,
                (username.strip().lower(), password_hash, full_name.strip(), role, _now_sast()),
            )
        return cursor.lastrowid

    def set_password(self, username: str, new_password_hash: str) -> None:
        with get_connection() as conn:
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE username = ?",
                (new_password_hash, username.strip().lower()),
            )

    def set_active(self, username: str, is_active: bool) -> None:
        """Admin-only: disable/enable an account without deleting it."""
        with get_connection() as conn:
            conn.execute(
                "UPDATE users SET is_active = ? WHERE username = ?",
                (1 if is_active else 0, username.strip().lower()),
            )