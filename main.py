"""
Lancet Histology LIS — application entry point.
Phase 10: logging is initialised first (so even startup failures are
captured to a file, not just lost in a windowed build with no
console). First-run admin setup runs before login on a fresh
install (zero users in the database). Fatal startup errors show a
message box instead of crashing invisibly.
"""

import logging
import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from app.logging_config import setup_logging
from app.version import APP_NAME, APP_VERSION
from app.db.schema import initialise_schema
from app.db.repositories.user_repo import UserRepository
from app.backup.backup_service import auto_backup_on_launch
from app.ui.first_run_dialog import FirstRunDialog
from app.ui.login_dialog import LoginDialog
from app.ui.main_window import MainWindow

logger = logging.getLogger(__name__)


def main() -> None:
    setup_logging()
    logger.info("%s v%s starting up", APP_NAME, APP_VERSION)

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)

    try:
        initialise_schema()
        auto_backup_on_launch()
    except Exception:
        logger.exception("Fatal error during startup")
        QMessageBox.critical(
            None, f"{APP_NAME} — Startup Error",
            "The application could not start due to a database or "
            "backup error. Please contact your administrator.\n\n"
            "Details have been written to the application's log file."
        )
        sys.exit(1)

    if not UserRepository().any_users_exist():
        logger.info("No users found — showing first-run admin setup")
        first_run = FirstRunDialog()
        if first_run.exec() != FirstRunDialog.DialogCode.Accepted:
            logger.info("First-run setup cancelled — exiting")
            sys.exit(0)

    login = LoginDialog()
    if login.exec() != LoginDialog.DialogCode.Accepted:
        logger.info("Login cancelled — exiting")
        sys.exit(0)

    window = MainWindow()
    window.show()
    logger.info("Main window shown — application ready")

    exit_code = app.exec()
    logger.info("%s exiting with code %s", APP_NAME, exit_code)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()