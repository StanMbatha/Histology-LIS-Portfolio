"""
Data access for the audit_log table.
Called by HistologyRepository — never directly by the UI.
"""

from typing import List, Tuple
from app.db.connection import get_connection


class AuditRepository:

    def log_create(self, lp_number: str, username: str, timestamp: str) -> None:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO audit_log
                    (lp_number, action, changed_by, changed_at, field_name, old_value, new_value)
                VALUES (?, 'CREATE', ?, ?, NULL, NULL, NULL)
                """,
                (lp_number, username, timestamp),
            )

    def log_update(
        self,
        lp_number: str,
        username: str,
        timestamp: str,
        changes: List[Tuple[str, str, str]],   # (field_name, old_value, new_value)
    ) -> None:
        with get_connection() as conn:
            conn.executemany(
                """
                INSERT INTO audit_log
                    (lp_number, action, changed_by, changed_at, field_name, old_value, new_value)
                VALUES (?, 'UPDATE', ?, ?, ?, ?, ?)
                """,
                [
                    (lp_number, username, timestamp, field, old, new)
                    for field, old, new in changes
                ],
            )

    def get_by_lp(self, lp_number: str) -> List[dict]:
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_log WHERE lp_number = ? ORDER BY changed_at DESC",
                (lp_number,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_all(self) -> List[dict]:
        """Admin-only: full department audit trail."""
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_log ORDER BY changed_at DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def get_by_user(self, username: str) -> List[dict]:
        """Admin-only: everything a specific staff member has ever touched."""
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_log WHERE changed_by = ? ORDER BY changed_at DESC",
                (username,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_department_activity_feed(self) -> list[dict]:
        """
        Admin-only: ONE row per LP number, showing only the most recent
        action on that case, joined with its current saved state.

        This is deliberately NOT a full history dump — it's an
        operational snapshot. Full per-LP history is still available
        via get_by_lp() when an admin drills into a specific case.
        """
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    h.lp_number,
                    h.specimen_type,
                    h.initial_status,
                    h.cassette_colour,
                    h.block_colour,
                    h.number_of_blocks,
                    h.grossing_technician,
                    h.embedding_technician,
                    h.microtomy_technician,
                    latest.action       AS last_action,
                    latest.changed_by   AS last_changed_by,
                    latest.changed_at   AS last_changed_at
                FROM histology_records h
                INNER JOIN (
                    -- For each LP, find the single most recent audit_log row.
                    -- We rank by changed_at DESC, then by id DESC as a
                    -- tiebreaker (handles same-second multi-field updates,
                    -- which insert several rows with identical timestamps).
                    SELECT a1.*
                    FROM audit_log a1
                    WHERE a1.id = (
                        SELECT a2.id
                        FROM audit_log a2
                        WHERE a2.lp_number = a1.lp_number
                        ORDER BY a2.changed_at DESC, a2.id DESC
                        LIMIT 1
                    )
                ) latest ON latest.lp_number = h.lp_number
                ORDER BY latest.changed_at DESC
                """
            ).fetchall()
        return [dict(r) for r in rows]

    def get_my_activity_feed(self, username: str) -> list[dict]:
        """
        Same shape as get_department_activity_feed(), but scoped to
        records the given user has created or most recently touched.
        Used for staff 'my work' printing in the reporting phase —
        kept here now so the query logic is settled before that UI
        is built.
        """
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    h.lp_number,
                    h.specimen_type,
                    h.initial_status,
                    h.cassette_colour,
                    h.block_colour,
                    h.number_of_blocks,
                    h.grossing_technician,
                    h.embedding_technician,
                    h.microtomy_technician,
                    latest.action       AS last_action,
                    latest.changed_by   AS last_changed_by,
                    latest.changed_at   AS last_changed_at
                FROM histology_records h
                INNER JOIN (
                    SELECT a1.*
                    FROM audit_log a1
                    WHERE a1.id = (
                        SELECT a2.id
                        FROM audit_log a2
                        WHERE a2.lp_number = a1.lp_number
                        ORDER BY a2.changed_at DESC, a2.id DESC
                        LIMIT 1
                    )
                ) latest ON latest.lp_number = h.lp_number
                WHERE h.created_by = ? OR h.updated_by = ?
                ORDER BY latest.changed_at DESC
                """,
                (username, username),
            ).fetchall()
        return [dict(r) for r in rows]