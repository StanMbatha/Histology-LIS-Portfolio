"""
Bootstrap configuration — Lancet Histology LIS.

This is the ONE thing that must be known before the database can even
be opened, so it cannot live inside the database itself.

Phase 10: PROJECT_ROOT now resolves correctly whether running from
source (`python main.py`) or as a PyInstaller-built .exe. A frozen
build's __file__ points inside a temporary extraction folder that is
wiped between launches — never safe to store config, data, backups,
or logs there. Instead PROJECT_ROOT is the folder the .exe itself
lives in. That means copying the build folder to another workstation
carries its own local data with it, and every install keeps separate
state unless an admin repoints the database to a shared network
location via System Settings (already supported — see
set_database_path below).
"""

import sys
import json
from pathlib import Path


def _detect_project_root() -> Path:
    if getattr(sys, "frozen", False):
        # Running as a PyInstaller .exe. sys.executable is the real
        # install location (onedir or onefile) — never sys._MEIPASS,
        # which is a temp folder that must not be written to.
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


PROJECT_ROOT = _detect_project_root()
CONFIG_PATH  = PROJECT_ROOT / "lis_config.json"

DEFAULT_DB_PATH     = PROJECT_ROOT / "data" / "histology_lis.db"
DEFAULT_BACKUP_PATH = PROJECT_ROOT / "backups"

_DEFAULTS = {
    "database_path": str(DEFAULT_DB_PATH),
    "backup_path":   str(DEFAULT_BACKUP_PATH),
}


def _load() -> dict:
    if not CONFIG_PATH.exists():
        _save(_DEFAULTS)
        return dict(_DEFAULTS)
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return dict(_DEFAULTS)

    merged = dict(_DEFAULTS)
    merged.update(data)
    return merged


def _save(data: dict) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def get_database_path() -> Path:
    return Path(_load()["database_path"])


def set_database_path(path: Path) -> None:
    data = _load()
    data["database_path"] = str(path)
    _save(data)


def get_backup_path() -> Path:
    return Path(_load()["backup_path"])


def set_backup_path(path: Path) -> None:
    data = _load()
    data["backup_path"] = str(path)
    _save(data)