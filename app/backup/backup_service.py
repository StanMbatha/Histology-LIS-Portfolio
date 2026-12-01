"""
Backup & Restore service — Lancet Histology LIS.
Phase 8: pure logic, no UI.
System Settings update: backup folder location now comes from the
bootstrap config instead of being derived from DB_PATH, so it can be
relocated independently of the database.

Responsibilities:
- Create timestamped backup copies of the SQLite database
- Validate backup files before restoring (checks it is a real SQLite DB
  and that it contains the expected tables)
- Restore from a chosen backup file (replaces the live DB)
- Auto-clean backups older than 30 days
- Auto-backup on every app launch (called from main.py)

Backup filenames:  histology_lis_backup_YYYYMMDD_HHMMSS.db
"""

import shutil
import sqlite3
from datetime import datetime, timezone, timedelta
from pathlib import Path

from app.db.connection import DB_PATH
from app.bootstrap_config import get_backup_path

SAST            = timezone(timedelta(hours=2))
BACKUP_DIR      = get_backup_path()
RETENTION_DAYS  = 30
FILENAME_PREFIX = "histology_lis_backup_"

REQUIRED_TABLES = {"users", "histology_records", "audit_log"}


def _now_sast() -> datetime:
    return datetime.now(SAST)


def _backup_filename(dt: datetime) -> str:
    return f"{FILENAME_PREFIX}{dt.strftime('%Y%m%d_%H%M%S')}.db"


def _ensure_backup_dir() -> None:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)


def create_backup() -> Path:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"No database found at {DB_PATH}. "
            "Cannot backup before the first record has been saved."
        )
    _ensure_backup_dir()
    dest = BACKUP_DIR / _backup_filename(_now_sast())
    shutil.copy2(DB_PATH, dest)
    return dest


def validate_backup(path: Path) -> tuple[bool, str]:
    if not path.exists():
        return False, "File does not exist."
    if path.stat().st_size == 0:
        return False, "File is empty."
    try:
        conn = sqlite3.connect(str(path))
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {row[0] for row in cursor.fetchall()}
        conn.close()
    except sqlite3.DatabaseError as exc:
        return False, f"Not a valid SQLite database: {exc}"

    missing = REQUIRED_TABLES - tables
    if missing:
        return False, (
            f"Backup is missing required tables: {', '.join(sorted(missing))}. "
            "This file may be from a different application."
        )
    return True, ""


def restore_backup(path: Path) -> Path:
    ok, reason = validate_backup(path)
    if not ok:
        raise ValueError(f"Backup validation failed: {reason}")
    safety_backup = create_backup()
    shutil.copy2(path, DB_PATH)
    return safety_backup


def list_backups() -> list[dict]:
    _ensure_backup_dir()
    files = sorted(BACKUP_DIR.glob(f"{FILENAME_PREFIX}*.db"), reverse=True)
    result = []
    for f in files:
        stat = f.stat()
        try:
            ts_str  = f.stem.replace(FILENAME_PREFIX, "")
            created = datetime.strptime(ts_str, "%Y%m%d_%H%M%S").replace(tzinfo=SAST)
        except ValueError:
            created = datetime.fromtimestamp(stat.st_mtime, tz=SAST)
        result.append({
            "path": f, "filename": f.name,
            "size_kb": round(stat.st_size / 1024, 1),
            "created_at": created,
        })
    return result


def clean_old_backups() -> int:
    _ensure_backup_dir()
    cutoff  = _now_sast() - timedelta(days=RETENTION_DAYS)
    deleted = 0
    for entry in list_backups():
        if entry["created_at"] < cutoff:
            try:
                entry["path"].unlink()
                deleted += 1
            except OSError:
                pass
    return deleted


def auto_backup_on_launch() -> Path | None:
    try:
        backup_path = create_backup()
        clean_old_backups()
        return backup_path
    except FileNotFoundError:
        return None