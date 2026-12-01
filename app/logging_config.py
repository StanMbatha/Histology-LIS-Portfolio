"""
Application-wide logging — Lancet Histology LIS.
Phase 10: rotating file logs so crashes/errors are recoverable after
deployment, without needing a console window attached to the .exe
(a --windowed PyInstaller build has no console to print to at all —
without this, an unhandled exception just vanishes).

Must be called once, as early as possible in main.py, before
QApplication or any other app code runs.
"""

import logging
import sys
from logging.handlers import RotatingFileHandler

from app.bootstrap_config import PROJECT_ROOT

LOG_DIR      = PROJECT_ROOT / "logs"
LOG_FILE     = LOG_DIR / "app.log"
MAX_BYTES    = 2 * 1024 * 1024   # 2 MB per file
BACKUP_COUNT = 5                 # ~12 MB worst case across rotated files


def setup_logging() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    handler = RotatingFileHandler(
        LOG_FILE, maxBytes=MAX_BYTES, backupCount=BACKUP_COUNT, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter(
        "%(asctime)s  %(levelname)-8s  %(name)s  —  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    ))

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)

    def _log_unhandled_exception(exc_type, exc_value, exc_tb):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        logging.getLogger("unhandled").critical(
            "Unhandled exception", exc_info=(exc_type, exc_value, exc_tb)
        )

    # Catches anything that escapes every try/except anywhere in the
    # app — including inside a Qt slot, which Qt would otherwise just
    # print to stderr (invisible in a --windowed build) and carry on,
    # or silently kill the process.
    sys.excepthook = _log_unhandled_exception

    logging.getLogger(__name__).info("Logging initialised — %s", LOG_FILE)