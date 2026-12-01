"""
Backup & Restore dialog — Lancet Histology LIS.
Phase 8: admin-only. Lists existing backups, allows manual backup,
restore from selected backup, and shows backup details.
"""

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QFileDialog, QHBoxLayout, QHeaderView,
    QLabel, QMessageBox, QPushButton, QSizePolicy,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from app import session
from app.backup.backup_service import (
    create_backup, restore_backup, list_backups,
    clean_old_backups, validate_backup, BACKUP_DIR, RETENTION_DAYS,
)

# ── Styles ────────────────────────────────────────────────────────────────────

DIALOG_STYLE = """
    QDialog, QWidget {
        background-color: #F0F2F5;
        font-family: 'Segoe UI', Arial, sans-serif;
        font-size: 13px;
        font-weight: 600;
        color: #0A0A0A;
    }
    QTableWidget {
        background-color: #FFFFFF;
        border: 2px solid #000000;
        gridline-color: #000000;
        font-size: 12px;
        font-weight: 600;
        selection-background-color: #D6E4F0;
    }
    QTableWidget::item { padding: 6px 10px; border-bottom: 1px solid #000000; }
    QHeaderView::section {
        background-color: #0A0A0A; color: #FFFFFF;
        font-weight: 800; font-size: 12px;
        padding: 8px 10px; border: none;
        border-right: 1px solid #444444;
    }
    QLabel#info_bar {
        background-color: #EBF2FA; color: #1B4F8A;
        font-size: 11px; font-weight: 700;
        padding: 6px 12px; border: 1px solid #9BBCD8;
    }
    QLabel#warn_bar {
        background-color: #FFF4D6; color: #6A4A00;
        font-size: 11px; font-weight: 700;
        padding: 6px 12px; border: 1px solid #D4A800;
    }
"""

def _btn(label: str, colour: str) -> QPushButton:
    shades = {
        "#1B4F8A": ("#154078", "#0F3060"),
        "#2E7D4E": ("#236040", "#1A4A30"),
        "#AA0000": ("#880000", "#660000"),
        "#3A3A3A": ("#222222", "#000000"),
        "#8A6A1B": ("#6A500F", "#4A380A"),
    }
    h, p = shades.get(colour, ("#333", "#111"))
    btn = QPushButton(label)
    btn.setFixedHeight(36)
    btn.setStyleSheet(f"""
        QPushButton {{
            background-color: {colour}; color: #FFFFFF;
            border: 2px solid #000000; border-radius: 0px;
            padding: 6px 20px; font-weight: 800; font-size: 12px;
        }}
        QPushButton:hover   {{ background-color: {h}; }}
        QPushButton:pressed {{ background-color: {p}; }}
        QPushButton:disabled {{
            background-color: #B0B0B0; color: #E8E8E8;
            border: 2px solid #888888;
        }}
    """)
    return btn


# ── Dialog ────────────────────────────────────────────────────────────────────

class BackupDialog(QDialog):

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Backup & Restore — Lancet Histology LIS")
        self.setMinimumSize(820, 520)
        self.resize(860, 540)
        self.setModal(True)

        self._build_ui()
        self.setStyleSheet(DIALOG_STYLE)
        self._load_backups()

    # ── UI ────────────────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_title_bar())

        body = QWidget()
        v = QVBoxLayout(body)
        v.setContentsMargins(16, 12, 16, 12)
        v.setSpacing(10)

        # Info bar
        info = QLabel(
            f"Backups are stored in:  {BACKUP_DIR}    |    "
            f"Retention: {RETENTION_DAYS} days    |    "
            f"Auto-backup runs on every application launch."
        )
        info.setObjectName("info_bar")
        info.setWordWrap(True)
        v.addWidget(info)

        # Action buttons
        btn_row = QHBoxLayout()
        self._btn_backup  = _btn("BACKUP NOW",        "#2E7D4E")
        self._btn_restore = _btn("RESTORE SELECTED",  "#AA0000")
        self._btn_browse  = _btn("RESTORE FROM FILE…","#8A6A1B")
        self._btn_refresh = _btn("REFRESH",           "#3A3A3A")

        self._btn_restore.setEnabled(False)

        self._btn_backup.clicked.connect(self._do_backup)
        self._btn_restore.clicked.connect(self._do_restore_selected)
        self._btn_browse.clicked.connect(self._do_restore_from_file)
        self._btn_refresh.clicked.connect(self._load_backups)

        for b in [self._btn_backup, self._btn_restore,
                  self._btn_browse, self._btn_refresh]:
            btn_row.addWidget(b)
        btn_row.addStretch()
        v.addLayout(btn_row)

        # Restore warning
        warn = QLabel(
            "WARNING: Restoring a backup will replace the current live database. "
            "A safety backup of the current data is automatically created before "
            "any restore operation."
        )
        warn.setObjectName("warn_bar")
        warn.setWordWrap(True)
        v.addWidget(warn)

        # Backup table
        self._table = QTableWidget()
        self._table.setColumnCount(4)
        self._table.setHorizontalHeaderLabels(
            ["Filename", "Created At (SAST)", "Size", "Age"]
        )
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(True)
        self._table.setSortingEnabled(False)
        self._table.itemSelectionChanged.connect(self._on_selection)
        v.addWidget(self._table, stretch=1)

        root.addWidget(body, stretch=1)
        root.addWidget(self._build_button_bar())

    def _build_title_bar(self) -> QWidget:
        w = QWidget()
        w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        w.setStyleSheet(
            "background-color: #1B4F8A; border-bottom: 3px solid #000000;"
        )
        w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        w.setFixedHeight(68)

        v = QVBoxLayout(w)
        v.setContentsMargins(20, 10, 20, 10)
        v.setSpacing(3)

        title = QLabel("BACKUP & RESTORE")
        title.setStyleSheet(
            "color: #FFFFFF; font-size: 16px; font-weight: 800; "
            "letter-spacing: 1px; background-color: transparent; border: none;"
        )
        sub = QLabel(
            f"Managed by: {session.get_current_user().full_name} (ADMIN)"
        )
        sub.setStyleSheet(
            "color: #D0E8FF; font-size: 11px; font-weight: 700; "
            "background-color: transparent; border: none;"
        )
        v.addWidget(title)
        v.addWidget(sub)
        return w

    def _build_button_bar(self) -> QWidget:
        w = QWidget()
        w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        w.setStyleSheet(
            "background-color: #E0E4EA; border-top: 2px solid #000000;"
        )
        w.setFixedHeight(62)
        h = QHBoxLayout(w)
        h.setContentsMargins(16, 12, 16, 12)
        h.addStretch()
        close_btn = _btn("CLOSE", "#1B4F8A")
        close_btn.setMinimumWidth(120)
        close_btn.clicked.connect(self.reject)
        h.addWidget(close_btn)
        return w

    # ── Data ─────────────────────────────────────────────────────────────────

    def _load_backups(self) -> None:
        backups = list_backups()
        self._backups = backups
        self._table.setRowCount(len(backups))

        now = datetime.now(backups[0]["created_at"].tzinfo) if backups else None

        for i, b in enumerate(backups):
            age_days = (now - b["created_at"]).days if now else 0
            age_str  = f"{age_days}d ago" if age_days > 0 else "Today"

            cells = [
                QTableWidgetItem(b["filename"]),
                QTableWidgetItem(b["created_at"].strftime("%Y-%m-%d  %H:%M:%S  (SAST)")),
                QTableWidgetItem(f"{b['size_kb']} KB"),
                QTableWidgetItem(age_str),
            ]
            cells[2].setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            cells[3].setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            for c, item in enumerate(cells):
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self._table.setItem(i, c, item)

        self._table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self._table.horizontalHeader().setStretchLastSection(False)
        self._table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        self._on_selection()

    def _selected_backup(self) -> dict | None:
        rows = self._table.selectedItems()
        if not rows:
            return None
        return self._backups[rows[0].row()]

    def _on_selection(self) -> None:
        self._btn_restore.setEnabled(self._selected_backup() is not None)

    # ── Actions ───────────────────────────────────────────────────────────────

    def _do_backup(self) -> None:
        reply = QMessageBox.question(
            self, "Create Backup",
            "Create a backup of the current database now?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            path = create_backup()
            clean_old_backups()
            QMessageBox.information(
                self, "Backup Created",
                f"Backup created successfully:\n{path.name}"
            )
            self._load_backups()
        except Exception as exc:
            QMessageBox.critical(self, "Backup Failed", str(exc))

    def _confirm_and_restore(self, path: Path) -> None:
        ok, reason = validate_backup(path)
        if not ok:
            QMessageBox.critical(
                self, "Invalid Backup",
                f"This file cannot be restored:\n\n{reason}"
            )
            return

        reply = QMessageBox.warning(
            self, "Confirm Restore",
            f"You are about to restore:\n{path.name}\n\n"
            "This will REPLACE the current live database.\n"
            "A safety backup of the current data will be created first.\n\n"
            "Are you sure you want to continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            safety = restore_backup(path)
            QMessageBox.information(
                self, "Restore Complete",
                f"Database restored from:\n{path.name}\n\n"
                f"A safety backup of the previous data was saved as:\n"
                f"{safety.name}\n\n"
                "Please restart the application for the restore to take full effect."
            )
            self._load_backups()
        except Exception as exc:
            QMessageBox.critical(self, "Restore Failed", str(exc))

    def _do_restore_selected(self) -> None:
        backup = self._selected_backup()
        if backup is None:
            return
        self._confirm_and_restore(backup["path"])

    def _do_restore_from_file(self) -> None:
        path_str, _ = QFileDialog.getOpenFileName(
            self,
            "Select Backup File",
            str(BACKUP_DIR),
            "Database Backup Files (*.db);;All Files (*)",
        )
        if not path_str:
            return
        self._confirm_and_restore(Path(path_str))