"""
Single source of truth for the SQLite database connection.
All repositories get their connection from here — nothing else
should ever call sqlite3.connect() directly.

The database's location is read from the bootstrap config
(app/bootstrap_config.py), not hardcoded, so an administrator can
relocate the database via System Settings without a code change.
"""

import sqlite3
from app.bootstrap_config import get_database_path

# Read once at import time. If the location changes via System
# Settings, the application must be restarted for it to take effect —
# the same restart requirement a database restore already has.
DB_PATH = get_database_path()


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn