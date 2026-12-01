"""
Schema migration: adds the four new histology fields that match the
department's existing paper form (block colour, tech & scribe initials,
embedding technician, microtomy technician).

Safe to run multiple times — checks which columns already exist before
adding anything, so it never errors on a second run and never touches
existing data.
"""

from app.db.connection import get_connection

NEW_COLUMNS = {
    "block_colour":          "TEXT NOT NULL DEFAULT ''",
    "tech_scribe_initials":  "TEXT NOT NULL DEFAULT ''",
    "embedding_technician":  "TEXT NOT NULL DEFAULT ''",
    "microtomy_technician":  "TEXT NOT NULL DEFAULT ''",
}


def migrate() -> None:
    with get_connection() as conn:
        existing = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(histology_records)").fetchall()
        }
        for column_name, column_def in NEW_COLUMNS.items():
            if column_name not in existing:
                conn.execute(
                    f"ALTER TABLE histology_records ADD COLUMN {column_name} {column_def}"
                )
                print(f"  Added column: {column_name}")
            else:
                print(f"  Column already exists, skipped: {column_name}")


if __name__ == "__main__":
    print("Running migration: add paper-form-aligned histology fields...")
    migrate()
    print("Migration complete.")