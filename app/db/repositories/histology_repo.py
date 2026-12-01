"""
Data access for histology_records.
This is the only place in the app that reads from or writes to
the histology_records table.
"""

from datetime import datetime, timezone, timedelta
from typing import List, Optional

from app.core.models import HistologyRecord
from app.db.connection import get_connection
from app.db.repositories.audit_repo import AuditRepository

SAST = timezone(timedelta(hours=2))

TRACKED_FIELDS = [
    "specimen_type",
    "number_of_blocks",
    "cassette_colour",
    "block_colour",
    "tech_scribe_initials",
    "vip_number",
    "initial_status",
    "grossing_technician",
    "embedding_technician",
    "microtomy_technician",
]


def _now_sast() -> str:
    return datetime.now(SAST).isoformat(timespec="seconds")


def _row_to_record(row) -> HistologyRecord:
    return HistologyRecord(
        lp_number=row["lp_number"],
        specimen_type=row["specimen_type"],
        number_of_blocks=row["number_of_blocks"],
        cassette_colour=row["cassette_colour"],
        block_colour=row["block_colour"],
        tech_scribe_initials=row["tech_scribe_initials"],
        vip_number=row["vip_number"],
        initial_status=row["initial_status"],
        grossing_technician=row["grossing_technician"],
        embedding_technician=row["embedding_technician"],
        microtomy_technician=row["microtomy_technician"],
        created_by=row["created_by"],
        created_at=datetime.fromisoformat(row["created_at"]) if row["created_at"] else None,
        updated_by=row["updated_by"],
        updated_at=datetime.fromisoformat(row["updated_at"]) if row["updated_at"] else None,
    )


class HistologyRepository:

    def get_by_lp(self, lp_number: str) -> Optional[HistologyRecord]:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM histology_records WHERE lp_number = ?",
                (lp_number,),
            ).fetchone()
        return _row_to_record(row) if row else None

    def get_all(self) -> List[HistologyRecord]:
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM histology_records ORDER BY created_at DESC"
            ).fetchall()
        return [_row_to_record(r) for r in rows]

    def get_by_user(self, username: str) -> List[HistologyRecord]:
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM histology_records WHERE created_by = ? ORDER BY created_at DESC",
                (username,),
            ).fetchall()
        return [_row_to_record(r) for r in rows]

    def get_by_date_range(self, from_dt: datetime, to_dt: datetime) -> List[HistologyRecord]:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM histology_records
                WHERE created_at >= ? AND created_at <= ?
                ORDER BY created_at DESC
                """,
                (from_dt.isoformat(timespec="seconds"), to_dt.isoformat(timespec="seconds")),
            ).fetchall()
        return [_row_to_record(r) for r in rows]

    def create(self, record: HistologyRecord, username: str) -> HistologyRecord:
        now = _now_sast()
        record.created_by = username
        record.created_at = datetime.fromisoformat(now)

        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO histology_records
                    (lp_number, specimen_type, number_of_blocks, cassette_colour,
                     block_colour, tech_scribe_initials, vip_number, initial_status,
                     grossing_technician, embedding_technician, microtomy_technician,
                     created_by, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.lp_number,
                    record.specimen_type,
                    record.number_of_blocks,
                    record.cassette_colour,
                    record.block_colour,
                    record.tech_scribe_initials,
                    record.vip_number,
                    record.initial_status,
                    record.grossing_technician,
                    record.embedding_technician,
                    record.microtomy_technician,
                    username,
                    now,
                ),
            )

        AuditRepository().log_create(record.lp_number, username, now)
        return record

    def update(
        self,
        existing: HistologyRecord,
        updated: HistologyRecord,
        username: str,
    ) -> HistologyRecord:
        """
        Compares every tracked field between existing and updated.
        Only writes to the database if at least one field actually changed.
        Each changed field gets its own audit_log row (old → new value).
        """
        changes = []
        for field in TRACKED_FIELDS:
            old_val = str(getattr(existing, field))
            new_val = str(getattr(updated, field))
            if old_val != new_val:
                changes.append((field, old_val, new_val))

        if not changes:
            return existing   # no-op: nothing actually changed

        now = _now_sast()
        updated.updated_by = username
        updated.updated_at = datetime.fromisoformat(now)

        with get_connection() as conn:
            conn.execute(
                """
                UPDATE histology_records SET
                    specimen_type=?, number_of_blocks=?, cassette_colour=?,
                    block_colour=?, tech_scribe_initials=?, vip_number=?,
                    initial_status=?, grossing_technician=?,
                    embedding_technician=?, microtomy_technician=?,
                    updated_by=?, updated_at=?
                WHERE lp_number=?
                """,
                (
                    updated.specimen_type,
                    updated.number_of_blocks,
                    updated.cassette_colour,
                    updated.block_colour,
                    updated.tech_scribe_initials,
                    updated.vip_number,
                    updated.initial_status,
                    updated.grossing_technician,
                    updated.embedding_technician,
                    updated.microtomy_technician,
                    username,
                    now,
                    updated.lp_number,
                ),
            )

        AuditRepository().log_update(updated.lp_number, username, now, changes)
        return updated