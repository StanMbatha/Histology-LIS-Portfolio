"""
Data access for the settings table (laboratory info, auto-logout,
logo, contact details). This table always has exactly one row (id=1),
seeded by schema.py's _seed_default_settings().

Database and backup LOCATIONS are NOT handled here — see
app/bootstrap_config.py for those.
"""

from app.db.connection import get_connection

DEFAULT_SETTINGS = {
    "laboratory_name":     "Lancet Laboratories",
    "department_name":     "Histology",
    "hospital_name":       "",
    "contact_phone":       "",
    "contact_email":       "",
    "address":             "",
    "auto_logout_minutes": 15,
    "logo_path":           "",
}


class SettingsRepository:

    def get_settings(self) -> dict:
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM settings WHERE id = 1").fetchone()
        return dict(row) if row else dict(DEFAULT_SETTINGS)

    def update_settings(self, values: dict) -> None:
        """Updates only the keys provided; anything not included is left untouched."""
        if not values:
            return
        columns    = list(values.keys())
        set_clause = ", ".join(f"{col} = ?" for col in columns)
        params     = [values[col] for col in columns]
        with get_connection() as conn:
            conn.execute(f"UPDATE settings SET {set_clause} WHERE id = 1", params)

    def get_auto_logout_minutes(self) -> int:
        try:
            return int(self.get_settings().get("auto_logout_minutes", 15))
        except (TypeError, ValueError):
            return 15