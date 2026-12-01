"""
System Settings dialog — Lancet Histology LIS.
Admin-only. Laboratory info, contact details, auto-logout timeout,
logo upload, and database/backup relocation.

Layout fix: title bar and Save/Cancel buttons are fixed top and
bottom. Everything between them sits inside a QScrollArea, so the
dialog never gets taller than the screen it opens on — it scrolls
instead of running off the bottom, on any monitor or resolution.

Relocating the database or backup folder writes to the bootstrap
config (app/bootstrap_config.py) and copies the live files to the new
location, but takes effect only after the application is restarted —
same pattern as a database restore.
"""

import shutil
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QGuiApplication
from PySide6.QtWidgets import (
    QDialog, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QScrollArea, QSizePolicy,
    QSpinBox, QVBoxLayout, QWidget,
)

from app import session, bootstrap_config
from app.db.connection import DB_PATH
from app.db.repositories.settings_repo import SettingsRepository

LOGO_DIR = bootstrap_config.PROJECT_ROOT / "assets" / "logos"

DIALOG_STYLE = """
    QDialog, QWidget {
        background-color: #F0F2F5;
        font-family: 'Segoe UI', Arial, sans-serif;
        font-size: 13px; font-weight: 600; color: #0A0A0A;
    }
    QScrollArea { border: none; background-color: #F0F2F5; }
    QScrollArea > QWidget > QWidget { background-color: #F0F2F5; }
    QLineEdit, QSpinBox {
        background-color: #FFFFFF; border: 2px solid #000000;
        border-radius: 0px; padding: 6px 10px;
        font-size: 13px; font-weight: 700; min-height: 32px;
    }
    QLineEdit:focus, QSpinBox:focus { border: 2px solid #1B4F8A; }
    QLabel#section_label {
        font-weight: 800; font-size: 11px; letter-spacing: 0.5px;
        color: #555555; text-transform: uppercase; padding-top: 10px;
    }
    QLabel#path_value {
        background-color: #E8ECF0; border: 1px solid #AAAAAA;
        padding: 7px 10px; font-weight: 700; font-size: 12px;
        color: #3A3A3A;
    }
    QLabel#restart_note {
        background-color: #FFF4D6; color: #6A4A00;
        border: 1px solid #D4A800; padding: 8px 10px;
        font-weight: 700; font-size: 11px;
    }
"""

def _btn(label: str, colour: str, width: int = 0) -> QPushButton:
    shades = {
        "#1B4F8A": ("#154078", "#0F3060"),
        "#2E7D4E": ("#236040", "#1A4A30"),
        "#3A3A3A": ("#222222", "#000000"),
        "#8A6A1B": ("#6A500F", "#4A380A"),
    }
    h, p = shades.get(colour, ("#333", "#111"))
    btn = QPushButton(label)
    btn.setFixedHeight(36)
    if width:
        btn.setMinimumWidth(width)
    btn.setStyleSheet(f"""
        QPushButton {{
            background-color: {colour}; color: #FFFFFF;
            border: 2px solid #000000; border-radius: 0px;
            padding: 6px 18px; font-weight: 800; font-size: 12px;
        }}
        QPushButton:hover   {{ background-color: {h}; }}
        QPushButton:pressed {{ background-color: {p}; }}
    """)
    return btn


# ── Sizing ────────────────────────────────────────────────────────────────────

DIALOG_WIDTH    = 560
MAX_HEIGHT_RATIO = 0.85   # never take more than 85% of available screen height
MIN_HEIGHT       = 420    # below this it's unusable, so stop shrinking and scroll


def _sized_for_screen(parent) -> tuple[int, int]:
    """
    Returns (width, height) that always fits the screen the dialog is
    about to open on — the primary screen if there's no parent window
    yet, otherwise whichever screen the parent window is currently on.
    """
    screen = (
        parent.window().screen() if parent is not None and parent.window()
        else QGuiApplication.primaryScreen()
    )
    available = screen.availableGeometry()
    height = min(int(available.height() * MAX_HEIGHT_RATIO), 760)
    height = max(height, min(MIN_HEIGHT, available.height() - 40))
    width  = min(DIALOG_WIDTH, available.width() - 40)
    return width, height


class SettingsDialog(QDialog):

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._repo = SettingsRepository()
        self._settings = self._repo.get_settings()
        self._pending_logo_path: str | None = None   # staged until Save

        self.setWindowTitle("System Settings — Lancet Histology LIS")

        width, height = _sized_for_screen(parent)
        self.resize(width, height)
        self.setMinimumSize(min(DIALOG_WIDTH, width), MIN_HEIGHT)
        # Resizable (not setFixedWidth) so the user can make it taller on
        # a bigger screen, or the window manager can constrain it on a
        # smaller one, without content ever being unreachable.
        self.setSizeGripEnabled(True)
        self.setModal(True)

        self._build_ui()
        self.setStyleSheet(DIALOG_STYLE)
        self._load_values()

    # ── UI ────────────────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_title_bar())
        root.addWidget(self._build_scroll_area(), stretch=1)
        root.addWidget(self._build_button_bar())

    def _build_scroll_area(self) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        body = QWidget()
        v = QVBoxLayout(body)
        v.setContentsMargins(28, 16, 28, 20)
        v.setSpacing(6)

        # ── Laboratory information ────────────────────────────────────────────
        lbl1 = QLabel("LABORATORY INFORMATION")
        lbl1.setObjectName("section_label")
        v.addWidget(lbl1)

        form = QFormLayout()
        form.setVerticalSpacing(8)
        form.setHorizontalSpacing(16)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self._f_lab   = QLineEdit()
        self._f_dept  = QLineEdit()
        self._f_hosp  = QLineEdit()
        self._f_phone = QLineEdit()
        self._f_email = QLineEdit()
        self._f_addr  = QLineEdit()

        form.addRow("Laboratory Name:", self._f_lab)
        form.addRow("Department:",      self._f_dept)
        form.addRow("Hospital/Facility:", self._f_hosp)
        form.addRow("Contact Phone:",   self._f_phone)
        form.addRow("Contact Email:",   self._f_email)
        form.addRow("Address:",         self._f_addr)
        v.addLayout(form)

        # ── Logo ─────────────────────────────────────────────────────────────
        lbl2 = QLabel("LOGO")
        lbl2.setObjectName("section_label")
        v.addWidget(lbl2)

        logo_row = QHBoxLayout()
        self._logo_preview = QLabel("No logo set")
        self._logo_preview.setFixedSize(80, 80)
        self._logo_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._logo_preview.setStyleSheet(
            "background-color: #FFFFFF; border: 2px solid #000000; font-size: 10px;"
        )
        browse_logo_btn = _btn("BROWSE...", "#1B4F8A")
        browse_logo_btn.clicked.connect(self._do_browse_logo)
        remove_logo_btn = _btn("REMOVE", "#3A3A3A")
        remove_logo_btn.clicked.connect(self._do_remove_logo)

        logo_row.addWidget(self._logo_preview)
        logo_row.addWidget(browse_logo_btn)
        logo_row.addWidget(remove_logo_btn)
        logo_row.addStretch()
        v.addLayout(logo_row)

        # ── Auto-logout ──────────────────────────────────────────────────────
        lbl3 = QLabel("SECURITY")
        lbl3.setObjectName("section_label")
        v.addWidget(lbl3)

        sec_form = QFormLayout()
        sec_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self._f_logout = QSpinBox()
        self._f_logout.setRange(1, 480)
        self._f_logout.setSuffix(" minutes")
        sec_form.addRow("Auto-logout after:", self._f_logout)
        v.addLayout(sec_form)

        # ── Database & backup locations ─────────────────────────────────────
        lbl4 = QLabel("DATABASE & BACKUP LOCATIONS")
        lbl4.setObjectName("section_label")
        v.addWidget(lbl4)

        db_row = QHBoxLayout()
        self._db_path_label = QLabel(str(DB_PATH))
        self._db_path_label.setObjectName("path_value")
        self._db_path_label.setWordWrap(True)
        change_db_btn = _btn("CHANGE...", "#8A6A1B")
        change_db_btn.clicked.connect(self._do_change_db_location)
        db_row.addWidget(self._db_path_label, stretch=1)
        db_row.addWidget(change_db_btn)
        v.addLayout(db_row)

        backup_row = QHBoxLayout()
        self._backup_path_label = QLabel(str(bootstrap_config.get_backup_path()))
        self._backup_path_label.setObjectName("path_value")
        self._backup_path_label.setWordWrap(True)
        change_backup_btn = _btn("CHANGE...", "#8A6A1B")
        change_backup_btn.clicked.connect(self._do_change_backup_location)
        backup_row.addWidget(self._backup_path_label, stretch=1)
        backup_row.addWidget(change_backup_btn)
        v.addLayout(backup_row)

        restart_note = QLabel(
            "Changing either location takes effect after the application is restarted."
        )
        restart_note.setObjectName("restart_note")
        restart_note.setWordWrap(True)
        v.addWidget(restart_note)

        v.addStretch()   # keeps content pinned to the top when the scroll
                          # area is taller than the content needs

        scroll.setWidget(body)
        return scroll

    def _build_title_bar(self) -> QWidget:
        w = QWidget()
        w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        w.setStyleSheet("background-color: #1B4F8A; border-bottom: 3px solid #000000;")
        w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        w.setFixedHeight(68)
        v = QVBoxLayout(w)
        v.setContentsMargins(20, 10, 20, 10)
        v.setSpacing(3)
        title = QLabel("SYSTEM SETTINGS")
        title.setStyleSheet(
            "color: #FFFFFF; font-size: 16px; font-weight: 800; "
            "letter-spacing: 1px; background-color: transparent; border: none;"
        )
        sub = QLabel(f"Managed by: {session.get_current_user().full_name} (ADMIN)")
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
        w.setStyleSheet("background-color: #E0E4EA; border-top: 2px solid #000000;")
        w.setFixedHeight(62)
        h = QHBoxLayout(w)
        h.setContentsMargins(16, 12, 16, 12)
        h.addStretch()
        cancel_btn = _btn("CANCEL", "#3A3A3A")
        cancel_btn.clicked.connect(self.reject)
        save_btn = _btn("SAVE SETTINGS", "#2E7D4E", 160)
        save_btn.clicked.connect(self._do_save)
        h.addWidget(cancel_btn)
        h.addSpacing(8)
        h.addWidget(save_btn)
        return w

    # ── Load / populate ──────────────────────────────────────────────────────

    def _load_values(self) -> None:
        s = self._settings
        self._f_lab.setText(s.get("laboratory_name", ""))
        self._f_dept.setText(s.get("department_name", ""))
        self._f_hosp.setText(s.get("hospital_name", ""))
        self._f_phone.setText(s.get("contact_phone", ""))
        self._f_email.setText(s.get("contact_email", ""))
        self._f_addr.setText(s.get("address", ""))
        self._f_logout.setValue(int(s.get("auto_logout_minutes", 15) or 15))
        self._refresh_logo_preview(s.get("logo_path", ""))

    def _refresh_logo_preview(self, path: str) -> None:
        if path and Path(path).exists():
            pix = QPixmap(path).scaled(
                76, 76, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._logo_preview.setPixmap(pix)
        else:
            self._logo_preview.setPixmap(QPixmap())
            self._logo_preview.setText("No logo set")

    # ── Logo actions ──────────────────────────────────────────────────────────

    def _do_browse_logo(self) -> None:
        path_str, _ = QFileDialog.getOpenFileName(
            self, "Select Logo Image", str(Path.home()),
            "Images (*.png *.jpg *.jpeg)",
        )
        if not path_str:
            return
        src = Path(path_str)
        LOGO_DIR.mkdir(parents=True, exist_ok=True)
        dest = LOGO_DIR / f"lab_logo{src.suffix.lower()}"
        shutil.copy2(src, dest)
        self._pending_logo_path = str(dest)
        self._refresh_logo_preview(str(dest))

    def _do_remove_logo(self) -> None:
        self._pending_logo_path = ""
        self._refresh_logo_preview("")

    # ── Location actions ────────────────────────────────────────────────────

    def _do_change_db_location(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self, "Select New Database Folder", str(DB_PATH.parent)
        )
        if not folder:
            return
        new_path = Path(folder) / DB_PATH.name

        reply = QMessageBox.warning(
            self, "Confirm Database Relocation",
            f"The database file will be copied to:\n{new_path}\n\n"
            "The original file is left in place as a safety copy.\n"
            "This takes effect only after you RESTART the application.\n\n"
            "Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            Path(folder).mkdir(parents=True, exist_ok=True)
            shutil.copy2(DB_PATH, new_path)
            bootstrap_config.set_database_path(new_path)
            self._db_path_label.setText(str(new_path))
            QMessageBox.information(
                self, "Location Updated",
                "Database location updated. Please restart the application."
            )
        except Exception as exc:
            QMessageBox.critical(self, "Relocation Failed", str(exc))

    def _do_change_backup_location(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self, "Select New Backup Folder", str(bootstrap_config.get_backup_path())
        )
        if not folder:
            return

        reply = QMessageBox.question(
            self, "Confirm Backup Relocation",
            f"New backups will be saved to:\n{folder}\n\n"
            "Existing backups are left in the old folder.\n"
            "This takes effect only after you RESTART the application.\n\n"
            "Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            Path(folder).mkdir(parents=True, exist_ok=True)
            bootstrap_config.set_backup_path(Path(folder))
            self._backup_path_label.setText(folder)
            QMessageBox.information(
                self, "Location Updated",
                "Backup location updated. Please restart the application."
            )
        except Exception as exc:
            QMessageBox.critical(self, "Relocation Failed", str(exc))

    # ── Save ──────────────────────────────────────────────────────────────────

    def _do_save(self) -> None:
        values = {
            "laboratory_name":     self._f_lab.text().strip(),
            "department_name":     self._f_dept.text().strip(),
            "hospital_name":       self._f_hosp.text().strip(),
            "contact_phone":       self._f_phone.text().strip(),
            "contact_email":       self._f_email.text().strip(),
            "address":             self._f_addr.text().strip(),
            "auto_logout_minutes": self._f_logout.value(),
        }
        if self._pending_logo_path is not None:
            values["logo_path"] = self._pending_logo_path

        try:
            self._repo.update_settings(values)
        except Exception as exc:
            QMessageBox.critical(self, "Save Failed", str(exc))
            return

        self.accept()