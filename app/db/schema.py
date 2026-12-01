"""
Creates all tables on first run. Safe to call every time the app
starts — CREATE TABLE IF NOT EXISTS means it never overwrites data.

Runs:
- migrate_add_block_fields: for installs that predate the paper-form-
  aligned fields (block colour, tech & scribe initials, embedding/
  microtomy technician).
- _seed_default_settings: ensures the single settings row (id=1)
  always exists, so SettingsRepository never has to handle a missing
  row.
"""

from app.db.connection import get_connection
from app.db.migrate_add_block_fields import migrate as migrate_block_fields


def initialise_schema() -> None:
    with get_connection() as conn:
        conn.executescript("""

            -- Staff accounts live here. Passwords are hashed.
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                username      TEXT    NOT NULL UNIQUE,
                password_hash TEXT    NOT NULL,
                full_name     TEXT    NOT NULL,
                role          TEXT    NOT NULL DEFAULT 'staff',
                is_active     INTEGER NOT NULL DEFAULT 1,
                created_at    TEXT    NOT NULL
            );

            -- One row per LP number. Only Histology-specific fields are stored here.
            -- Patient demographics never touch this database.
            CREATE TABLE IF NOT EXISTS histology_records (
                id                     INTEGER PRIMARY KEY AUTOINCREMENT,
                lp_number              TEXT    NOT NULL UNIQUE,
                specimen_type          TEXT    NOT NULL DEFAULT '',
                number_of_blocks       INTEGER NOT NULL DEFAULT 0,
                cassette_colour        TEXT    NOT NULL DEFAULT '',
                block_colour           TEXT    NOT NULL DEFAULT '',
                tech_scribe_initials   TEXT    NOT NULL DEFAULT '',
                vip_number             TEXT    NOT NULL DEFAULT '',
                initial_status         TEXT    NOT NULL DEFAULT '',
                grossing_technician    TEXT    NOT NULL DEFAULT '',
                embedding_technician   TEXT    NOT NULL DEFAULT '',
                microtomy_technician   TEXT    NOT NULL DEFAULT '',
                created_by             TEXT    NOT NULL,
                created_at             TEXT    NOT NULL,
                updated_by             TEXT,
                updated_at             TEXT
            );

            -- Every create and every field-level change gets its own row.
            -- Audit records are immutable — nothing in the app ever
            -- UPDATEs or DELETEs a row in this table, admins included.
            CREATE TABLE IF NOT EXISTS audit_log (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                lp_number   TEXT    NOT NULL,
                action      TEXT    NOT NULL,
                changed_by  TEXT    NOT NULL,
                changed_at  TEXT    NOT NULL,
                field_name  TEXT,
                old_value   TEXT,
                new_value   TEXT
            );

            -- System Settings: exactly one row (id fixed at 1).
            -- Database/backup LOCATIONS deliberately live OUTSIDE this
            -- table, in the bootstrap config, to avoid the circularity
            -- of the database needing to know where it is stored.
            CREATE TABLE IF NOT EXISTS settings (
                id                   INTEGER PRIMARY KEY CHECK (id = 1),
                laboratory_name      TEXT    NOT NULL DEFAULT 'Lancet Laboratories',
                department_name      TEXT    NOT NULL DEFAULT 'Histology',
                hospital_name        TEXT    NOT NULL DEFAULT '',
                contact_phone        TEXT    NOT NULL DEFAULT '',
                contact_email        TEXT    NOT NULL DEFAULT '',
                address              TEXT    NOT NULL DEFAULT '',
                auto_logout_minutes  INTEGER NOT NULL DEFAULT 15,
                logo_path            TEXT    NOT NULL DEFAULT ''
            );

        """)

    migrate_block_fields()
    _seed_default_settings()


def _seed_default_settings() -> None:
    """Inserts the single settings row if it doesn't exist yet. No-op otherwise."""
    with get_connection() as conn:
        row = conn.execute("SELECT id FROM settings WHERE id = 1").fetchone()
        if row is None:
            conn.execute("INSERT INTO settings (id) VALUES (1)")