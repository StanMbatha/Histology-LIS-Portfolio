"""
Main application window — Lancet Histology LIS.
Phase 9: header badge is now a clickable dropdown menu:
  My Profile | Change Password → ProfileDialog
  Log Out → closes MainWindow, re-shows LoginDialog
"""

import sys
from datetime import datetime
from typing import Optional

from PySide6.QtCore import Qt, QTimer, QEvent
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFormLayout, QFrame, QGroupBox,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMenu,
    QMessageBox, QPushButton, QSpinBox, QStatusBar,
    QVBoxLayout, QWidget,
)

from app import session
from app.core.models import HistologyRecord, Patient
from app.core.patient_lookup import get_patient_lookup_service
from app.core.patient_lookup.base import PatientNotFoundError
from app.db.repositories.histology_repo import HistologyRepository
from app.ui.audit_dialog import AuditTrailDialog
from app.ui.backup_dialog import BackupDialog
from app.ui.profile_dialog import ProfileDialog
from app.ui.report_dialog import ReportDialog
from app.ui.user_management_dialog import UserManagementDialog
from app.ui.settings_dialog import SettingsDialog
from app.db.repositories.settings_repo import SettingsRepository


SPECIMEN_TYPES = [
    "", "Skin biopsy", "Core biopsy", "Excision", "Curettage",
    "Resection", "Endoscopy biopsy", "Colposcopy biopsy",
    "Lymph node", "Bone marrow", "Liver biopsy", "Other",
]

CASSETTE_COLOURS = [
    "", "White", "Yellow", "Blue", "Orange", "Pink", "Green", "Black",
]

INITIAL_STATUSES = [
    "", "Received", "Grossing", "Embedding", "Sectioning",
    "Staining", "Reporting", "Complete",
]


STYLESHEET = """
    QMainWindow, QWidget {
        background-color: #F0F2F5;
        font-family: 'Segoe UI', Arial, sans-serif;
        font-size: 13px; font-weight: 600; color: #0A0A0A;
    }

    #header { background-color: #1B4F8A; }

    #app_title {
        color: #FFFFFF; font-size: 22px; font-weight: 800;
        letter-spacing: 0.5px; background-color: transparent;
        text-decoration: none; border: none;
    }

    #dept_label {
        color: #A8CBEE; font-size: 13px; font-weight: 700;
        background-color: transparent; text-decoration: none; border: none;
    }

    QPushButton#user_badge {
        color: #FFFFFF; font-size: 12px; font-weight: 700;
        background-color: #154078; padding: 5px 14px;
        border-radius: 4px; border: 1px solid #4080B0;
        text-align: left;
    }

    QPushButton#user_badge:hover   { background-color: #1A5090; }
    QPushButton#user_badge:pressed { background-color: #0F3060; }

    #header_divider {
        background-color: #000000; max-height: 3px; min-height: 3px; border: none;
    }

    #lookup_bar { background-color: #FFFFFF; border-bottom: 2px solid #000000; }

    #lookup_label {
        font-size: 13px; font-weight: 800; color: #0A0A0A;
        background-color: transparent;
    }

    #lp_input {
        font-size: 14px; font-weight: 700; padding: 5px 10px;
        border: 2px solid #1B4F8A; border-radius: 4px;
        background-color: #FFFFFF; color: #0A0A0A;
    }

    #lp_input:focus { border: 2px solid #2E7D4E; }

    QGroupBox {
        font-weight: 800; font-size: 13px; border: 2px solid #000000;
        border-radius: 0px; padding-top: 28px; margin-top: 12px;
        background-color: #FFFFFF;
    }

    QGroupBox::title {
        subcontrol-origin: margin; subcontrol-position: top left;
        left: 0px; top: 0px; padding: 4px 16px;
        background-color: #000000; color: #FFFFFF;
        font-weight: 800; font-size: 12px; letter-spacing: 1px;
        border-radius: 0px;
    }

    #patient_group { border: 2px solid #000000; }
    #patient_group::title { background-color: #1B4F8A; color: #FFFFFF; }

    #histology_group { border: 2px solid #000000; }
    #histology_group::title { background-color: #2E7D4E; color: #FFFFFF; }

    QFormLayout QLabel {
        font-weight: 800; font-size: 12px; color: #0A0A0A;
        padding-right: 8px; text-transform: uppercase;
        letter-spacing: 0.4px; background-color: transparent;
    }

    QLineEdit[readOnly="true"] {
        background-color: #D6E4F0; border: 1px solid #000000;
        border-radius: 0px; padding: 5px 10px;
        color: #0A0A0A; font-weight: 700; font-size: 13px;
    }

    QLineEdit:enabled:not([readOnly="true"]) {
        background-color: #FFFFFF; border: 1px solid #000000;
        border-radius: 0px; padding: 5px 10px;
        font-weight: 700; color: #0A0A0A;
    }

    QLineEdit:enabled:not([readOnly="true"]):focus { border: 2px solid #1B4F8A; }

    QComboBox, QSpinBox {
        background-color: #FFFFFF; border: 1px solid #000000;
        border-radius: 0px; padding: 5px 10px;
        font-weight: 700; color: #0A0A0A;
    }

    QComboBox:focus, QSpinBox:focus { border: 2px solid #1B4F8A; }

    QComboBox::drop-down { border-left: 1px solid #000000; width: 24px; }

    QComboBox:disabled, QSpinBox:disabled, QLineEdit:disabled {
        background-color: #E8ECF0; color: #888888; border: 1px solid #AAAAAA;
    }

    #row_divider {
        background-color: #000000; max-height: 1px; min-height: 1px; border: none;
    }

    #section_divider {
        background-color: #000000; max-height: 2px; min-height: 2px; border: none;
    }

    #panel_divider {
        background-color: #000000; max-width: 2px; min-width: 2px; border: none;
    }

    #audit_label {
        color: #1A1A1A; font-size: 13px; font-weight: 700;
        background-color: transparent;
    }

    #readonly_note {
        color: #1B4F8A; font-size: 11px; font-weight: 700;
        padding: 6px 0; border-top: 1px solid #000000;
        margin-top: 4px; background-color: transparent;
    }

    QPushButton#lookup_btn {
        background-color: #1B4F8A; color: #FFFFFF;
        border: 2px solid #000000; border-radius: 0px;
        padding: 6px 22px; font-weight: 800; font-size: 13px;
    }

    QPushButton#lookup_btn:hover   { background-color: #154078; }
    QPushButton#lookup_btn:pressed { background-color: #0F3060; }

    QPushButton#clear_btn {
        background-color: #3A3A3A; color: #FFFFFF;
        border: 2px solid #000000; border-radius: 0px;
        padding: 6px 16px; font-weight: 800; font-size: 13px;
    }

    QPushButton#clear_btn:hover { background-color: #222222; }

    QPushButton#audit_btn {
        background-color: #5A3A8A; color: #FFFFFF;
        border: 2px solid #000000; border-radius: 0px;
        padding: 6px 16px; font-weight: 800; font-size: 13px;
    }

    QPushButton#audit_btn:hover   { background-color: #4A2A7A; }
    QPushButton#audit_btn:pressed { background-color: #3A1A6A; }

    QPushButton#audit_btn:disabled {
        background-color: #B0B0B0; color: #E8E8E8; border: 2px solid #888888;
    }

    QPushButton#report_btn {
        background-color: #2E7D4E; color: #FFFFFF;
        border: 2px solid #000000; border-radius: 0px;
        padding: 6px 16px; font-weight: 800; font-size: 13px;
    }

    QPushButton#report_btn:hover   { background-color: #236040; }
    QPushButton#report_btn:pressed { background-color: #1A4A30; }

    QPushButton#admin_menu_btn {
        background-color: #8A4A1B; color: #FFFFFF;
        border: 2px solid #000000; border-radius: 0px;
        padding: 6px 16px; font-weight: 800; font-size: 13px;
    }

    QPushButton#admin_menu_btn:hover   { background-color: #6A3A14; }
    QPushButton#admin_menu_btn:pressed { background-color: #4A2A0E; }

    QPushButton#save_btn {
        background-color: #2E7D4E; color: #FFFFFF;
        border: 2px solid #000000; border-radius: 0px;
        padding: 10px 36px; font-weight: 800; font-size: 14px;
        letter-spacing: 0.5px;
    }

    QPushButton#save_btn:hover   { background-color: #236040; }
    QPushButton#save_btn:pressed { background-color: #1A4A30; }

    QPushButton#save_btn:disabled {
        background-color: #B0B0B0; color: #E8E8E8; border: 2px solid #888888;
    }

    QMenu {
        background-color: #FFFFFF; border: 2px solid #000000;
        font-size: 13px; font-weight: 700;
    }

    QMenu::item { padding: 8px 28px; color: #0A0A0A; }
    QMenu::item:selected { background-color: #1B4F8A; color: #FFFFFF; }
    QMenu::separator { height: 1px; background-color: #000000; margin: 2px 0px; }

    QStatusBar {
        background-color: #1B4F8A; color: #FFFFFF;
        font-size: 12px; font-weight: 700; border-top: 2px solid #000000;
    }
"""


def _fmt_dt(dt: Optional[datetime]) -> str:
    if dt is None:
        return "—"
    return dt.strftime("%Y-%m-%d  %H:%M:%S") + "  (SAST)"


def _make_ro_field() -> QLineEdit:
    f = QLineEdit()
    f.setReadOnly(True)
    f.setFixedHeight(34)
    return f


def _make_audit_label() -> QLabel:
    lbl = QLabel("—")
    lbl.setObjectName("audit_label")
    return lbl


def _row_divider() -> QFrame:
    d = QFrame()
    d.setObjectName("row_divider")
    d.setFrameShape(QFrame.Shape.HLine)
    return d


def _section_divider() -> QFrame:
    d = QFrame()
    d.setObjectName("section_divider")
    d.setFrameShape(QFrame.Shape.HLine)
    return d


def _set_combo(combo: QComboBox, value: str) -> None:
    idx = combo.findText(value)
    combo.setCurrentIndex(idx if idx >= 0 else 0)


class MainWindow(QMainWindow):

    def __init__(self) -> None:
        super().__init__()
        self._patient: Optional[Patient] = None
        self._existing_record: Optional[HistologyRecord] = None
        self._lookup_svc = get_patient_lookup_service()
        self._repo = HistologyRepository()
        self._settings_repo = SettingsRepository()
        self._idle_timer = QTimer(self)
        self._idle_timer.setSingleShot(True)
        self._idle_timer.timeout.connect(self._on_idle_timeout)
        self._apply_auto_logout_setting()
        QApplication.instance().installEventFilter(self)

        self.setWindowTitle("Lancet Histology LIS")
        self.setMinimumSize(1100, 840)

        self._build_ui()
        self.setStyleSheet(STYLESHEET)
        self._set_histology_enabled(False)
        self.setStatusBar(QStatusBar())
        self._status("Ready — scan or enter an LP number to begin.")

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        vbox = QVBoxLayout(root)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(0)
        vbox.addWidget(self._build_header())
        vbox.addWidget(self._build_header_divider())
        vbox.addWidget(self._build_lookup_bar())
        vbox.addWidget(self._build_content(), stretch=1)

    def _build_header(self) -> QWidget:
        w = QWidget()
        w.setObjectName("header")
        w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        h = QHBoxLayout(w)
        h.setContentsMargins(20, 12, 20, 12)
        h.setSpacing(10)

        left = QVBoxLayout()
        left.setSpacing(2)
        title = QLabel("Lancet Histology LIS")
        title.setObjectName("app_title")
        dept = QLabel("Histology Department")
        dept.setObjectName("dept_label")
        left.addWidget(title)
        left.addWidget(dept)

        user = session.get_current_user()

        # User badge is now a QPushButton that opens a dropdown menu
        self._user_badge = QPushButton(
            f"  {user.full_name}  |  {user.role.upper()}  ▾"
        )
        self._user_badge.setObjectName("user_badge")
        self._user_badge.setFixedHeight(36)
        self._user_badge.clicked.connect(self._show_user_menu)

        h.addLayout(left)
        h.addStretch()
        h.addWidget(self._user_badge)
        return w

    def _show_user_menu(self) -> None:
        menu = QMenu(self)
        menu.addAction("My Profile", self._do_profile)
        menu.addSeparator()
        menu.addAction("Log Out", self._do_logout)
        btn = self._user_badge
        menu.exec(btn.mapToGlobal(btn.rect().bottomLeft()))

    def _build_header_divider(self) -> QFrame:
        d = QFrame()
        d.setObjectName("header_divider")
        d.setFrameShape(QFrame.Shape.HLine)
        return d

    def _build_lookup_bar(self) -> QWidget:
        w = QWidget()
        w.setObjectName("lookup_bar")
        h = QHBoxLayout(w)
        h.setContentsMargins(20, 10, 20, 10)
        h.setSpacing(10)

        lbl = QLabel("LP NUMBER:")
        lbl.setObjectName("lookup_label")

        self._lp_input = QLineEdit()
        self._lp_input.setObjectName("lp_input")
        self._lp_input.setPlaceholderText(
            "Scan barcode or type LP number and press Enter…"
        )
        self._lp_input.setFixedWidth(360)
        self._lp_input.setFixedHeight(36)
        self._lp_input.returnPressed.connect(self._do_lookup)

        self._lookup_btn = QPushButton("LOOK UP")
        self._lookup_btn.setObjectName("lookup_btn")
        self._lookup_btn.setFixedHeight(36)
        self._lookup_btn.clicked.connect(self._do_lookup)

        self._clear_btn = QPushButton("CLEAR")
        self._clear_btn.setObjectName("clear_btn")
        self._clear_btn.setFixedHeight(36)
        self._clear_btn.clicked.connect(self._do_clear)

        self._audit_btn = QPushButton("VIEW AUDIT TRAIL")
        self._audit_btn.setObjectName("audit_btn")
        self._audit_btn.setFixedHeight(36)
        self._audit_btn.setEnabled(False)
        self._audit_btn.clicked.connect(self._do_view_audit)

        self._report_btn = QPushButton("EXPORT REPORT")
        self._report_btn.setObjectName("report_btn")
        self._report_btn.setFixedHeight(36)
        self._report_btn.clicked.connect(self._do_export_report)

        h.addWidget(lbl)
        h.addWidget(self._lp_input)
        h.addWidget(self._lookup_btn)
        h.addWidget(self._clear_btn)
        h.addWidget(self._audit_btn)
        h.addWidget(self._report_btn)

        if session.is_admin():
            self._admin_btn = QPushButton("ADMIN  ▾")
            self._admin_btn.setObjectName("admin_menu_btn")
            self._admin_btn.setFixedHeight(36)
            self._admin_btn.clicked.connect(self._show_admin_menu)
            h.addWidget(self._admin_btn)

        h.addStretch()
        return w

    def _show_admin_menu(self) -> None:
        menu = QMenu(self)
        menu.addAction("System Settings", self._do_settings)
        menu.addSeparator()
        menu.addAction("Backup & Restore", self._do_backup)
        menu.addSeparator()
        menu.addAction("Manage Users", self._do_manage_users)
        btn = self._admin_btn
        menu.exec(btn.mapToGlobal(btn.rect().bottomLeft()))

    def _do_settings(self) -> None:
        dlg = SettingsDialog(parent=self)
        if dlg.exec() == SettingsDialog.DialogCode.Accepted:
            self._apply_auto_logout_setting()

    def _apply_auto_logout_setting(self) -> None:
        minutes = self._settings_repo.get_auto_logout_minutes()
        self._idle_timeout_ms = max(minutes, 1) * 60 * 1000
        self._idle_timer.start(self._idle_timeout_ms)

    def eventFilter(self, obj, event) -> bool:
        if event.type() in (
            QEvent.Type.MouseButtonPress, QEvent.Type.MouseMove,
            QEvent.Type.KeyPress, QEvent.Type.Wheel,
        ):
            self._idle_timer.start(self._idle_timeout_ms)
        return super().eventFilter(obj, event)

    def _on_idle_timeout(self) -> None:
        QMessageBox.information(
            self, "Session Timed Out",
            "You have been logged out automatically due to inactivity."
        )
        session.clear()
        self.close()
        from app.ui.login_dialog import LoginDialog
        login = LoginDialog()
        if login.exec() == LoginDialog.DialogCode.Accepted:
            new_window = MainWindow()
            new_window.show()
            QApplication.instance()._main_window = new_window

    def closeEvent(self, event) -> None:
        QApplication.instance().removeEventFilter(self)
        super().closeEvent(event)

    def _build_content(self) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(16, 16, 16, 16)
        h.setSpacing(0)
        h.addWidget(self._build_patient_panel(), stretch=5)
        div = QFrame()
        div.setObjectName("panel_divider")
        div.setFrameShape(QFrame.Shape.VLine)
        h.addWidget(div)
        h.addWidget(self._build_histology_panel(), stretch=6)
        return w

    # ── Patient panel ─────────────────────────────────────────────────────────

    def _build_patient_panel(self) -> QGroupBox:
        box = QGroupBox("PATIENT INFORMATION  —  READ ONLY")
        box.setObjectName("patient_group")
        form = QFormLayout(box)
        form.setVerticalSpacing(0)
        form.setHorizontalSpacing(12)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        form.setContentsMargins(12, 8, 12, 12)

        self._f_lp = _make_ro_field()
        self._f_firstname = _make_ro_field()
        self._f_surname = _make_ro_field()
        self._f_gender = _make_ro_field()
        self._f_dob = _make_ro_field()
        self._f_id = _make_ro_field()
        self._f_coll_date = _make_ro_field()
        self._f_coll_time = _make_ro_field()
        self._f_email = _make_ro_field()
        self._f_contact = _make_ro_field()

        fields = [
            ("LP Number", self._f_lp),
            ("First Name", self._f_firstname),
            ("Surname", self._f_surname),
            ("Gender", self._f_gender),
            ("Date of Birth", self._f_dob),
            ("ID / Passport", self._f_id),
            ("Collection Date", self._f_coll_date),
            ("Collection Time", self._f_coll_time),
            ("Email Address", self._f_email),
            ("Contact Number", self._f_contact),
        ]

        for i, (label, widget) in enumerate(fields):
            form.addRow(f"{label}:", widget)
            if i < len(fields) - 1:
                form.addRow(_row_divider())

        note = QLabel(
            "These fields are sourced directly from the external\n"
            "laboratory system and cannot be edited in this application."
        )
        note.setObjectName("readonly_note")
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        form.addRow(note)
        return box

    # ── Histology panel ───────────────────────────────────────────────────────

    def _build_histology_panel(self) -> QGroupBox:
        box = QGroupBox("HISTOLOGY RECORD")
        box.setObjectName("histology_group")
        root_v = QVBoxLayout(box)
        root_v.setSpacing(0)
        root_v.setContentsMargins(12, 8, 12, 12)

        form = QFormLayout()
        form.setVerticalSpacing(0)
        form.setHorizontalSpacing(12)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self._f_specimen = QComboBox()
        self._f_specimen.addItems(SPECIMEN_TYPES)
        self._f_specimen.setFixedHeight(34)

        self._f_blocks = QSpinBox()
        self._f_blocks.setRange(0, 999)
        self._f_blocks.setFixedHeight(34)

        self._f_cassette = QComboBox()
        self._f_cassette.addItems(CASSETTE_COLOURS)
        self._f_cassette.setFixedHeight(34)

        self._f_block_colour = QComboBox()
        self._f_block_colour.addItems(CASSETTE_COLOURS)
        self._f_block_colour.setFixedHeight(34)

        self._f_tech_scribe = QLineEdit()
        self._f_tech_scribe.setPlaceholderText("e.g. TM / JS")
        self._f_tech_scribe.setFixedHeight(34)

        self._f_vip = QLineEdit()
        self._f_vip.setPlaceholderText("e.g. VIP-001")
        self._f_vip.setFixedHeight(34)

        self._f_status = QComboBox()
        self._f_status.addItems(INITIAL_STATUSES)
        self._f_status.setFixedHeight(34)

        self._f_tech = QLineEdit()
        self._f_tech.setPlaceholderText("Full name of grossing technician")
        self._f_tech.setFixedHeight(34)

        self._f_embed_tech = QLineEdit()
        self._f_embed_tech.setPlaceholderText("Embedding technician")
        self._f_embed_tech.setFixedHeight(34)

        self._f_microtomy_tech = QLineEdit()
        self._f_microtomy_tech.setPlaceholderText("Microtomy technician")
        self._f_microtomy_tech.setFixedHeight(34)

        histo_fields = [
            ("Specimen Type", self._f_specimen),
            ("Number of Blocks", self._f_blocks),
            ("Cassette Colour", self._f_cassette),
            ("Colour of Blocks", self._f_block_colour),
            ("Tech & Scribe Initials", self._f_tech_scribe),
            ("VIP Number", self._f_vip),
            ("Initial Status", self._f_status),
            ("Grossing Technician", self._f_tech),
            ("Embedding Technician", self._f_embed_tech),
            ("Microtomy Technician", self._f_microtomy_tech),
        ]

        for i, (label, widget) in enumerate(histo_fields):
            form.addRow(f"{label}:", widget)
            if i < len(histo_fields) - 1:
                form.addRow(_row_divider())

        form.addRow(_section_divider())

        self._lbl_created_by = _make_audit_label()
        self._lbl_created_at = _make_audit_label()
        self._lbl_updated_by = _make_audit_label()
        self._lbl_updated_at = _make_audit_label()

        for i, (label, widget) in enumerate([
            ("Created By", self._lbl_created_by),
            ("Created At", self._lbl_created_at),
            ("Updated By", self._lbl_updated_by),
            ("Updated At", self._lbl_updated_at),
        ]):
            form.addRow(f"{label}:", widget)
            if i < 3:
                form.addRow(_row_divider())

        root_v.addLayout(form)
        root_v.addStretch()

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self._save_btn = QPushButton("SAVE RECORD")
        self._save_btn.setObjectName("save_btn")
        self._save_btn.setFixedHeight(44)
        self._save_btn.setMinimumWidth(180)
        self._save_btn.clicked.connect(self._do_save)

        btn_row.addWidget(self._save_btn)
        root_v.addLayout(btn_row)

        return box

    # ── Event handlers ────────────────────────────────────────────────────────

    def _do_lookup(self) -> None:
        lp = self._lp_input.text().strip().upper()

        if not lp:
            self._status("Please enter or scan an LP number.", error=True)
            return

        try:
            patient = self._lookup_svc.get_patient_by_lp(lp)
        except PatientNotFoundError:
            self._status(
                f"No patient found for LP number '{lp}'.",
                error=True
            )
            self._clear_patient_fields()
            self._set_histology_enabled(False)
            return
        except Exception as exc:
            self._status(f"Lookup failed: {exc}", error=True)
            return

        self._patient = patient
        self._populate_patient_fields(patient)

        existing = self._repo.get_by_lp(lp)
        self._existing_record = existing

        if existing:
            self._populate_histology_fields(existing)
            self._status(
                f"Record loaded  |  {patient.first_name} {patient.surname}  |  "
                f"LP: {lp}  |  Last updated: {_fmt_dt(existing.updated_at)}"
            )
        else:
            self._clear_histology_fields()
            self._status(
                f"Patient found  |  {patient.first_name} {patient.surname}  |  "
                f"LP: {lp}  |  No histology record yet — complete the form and save."
            )

        self._set_histology_enabled(True)

    def _do_save(self) -> None:
        if self._patient is None:
            return

        record = HistologyRecord(
            lp_number=self._patient.lp_number,
            specimen_type=self._f_specimen.currentText(),
            number_of_blocks=self._f_blocks.value(),
            cassette_colour=self._f_cassette.currentText(),
            block_colour=self._f_block_colour.currentText(),
            tech_scribe_initials=self._f_tech_scribe.text().strip(),
            vip_number=self._f_vip.text().strip(),
            initial_status=self._f_status.currentText(),
            grossing_technician=self._f_tech.text().strip(),
            embedding_technician=self._f_embed_tech.text().strip(),
            microtomy_technician=self._f_microtomy_tech.text().strip(),
        )

        username = session.get_current_user().username

        try:
            if self._existing_record is None:
                saved = self._repo.create(record, username)
                self._existing_record = saved
                self._status(
                    f"Record created  |  LP {record.lp_number}  |  "
                    f"by {username}  |  {_fmt_dt(saved.created_at)}"
                )
            else:
                saved = self._repo.update(
                    self._existing_record,
                    record,
                    username
                )
                self._existing_record = saved
                self._status(
                    f"Record updated  |  LP {record.lp_number}  |  "
                    f"by {username}  |  {_fmt_dt(saved.updated_at)}"
                )

            self._populate_audit_labels(self._existing_record)

        except Exception as exc:
            QMessageBox.critical(self, "Save Failed", str(exc))
            self._status(f"Save failed: {exc}", error=True)

    def _do_clear(self) -> None:
        self._patient = None
        self._existing_record = None
        self._lp_input.clear()
        self._clear_patient_fields()
        self._clear_histology_fields()
        self._set_histology_enabled(False)
        self._status("Ready — scan or enter an LP number to begin.")
        self._lp_input.setFocus()

    def _do_view_audit(self) -> None:
        if self._patient is None:
            return

        AuditTrailDialog(
            lp_number=self._patient.lp_number,
            parent=self
        ).exec()

    def _do_export_report(self) -> None:
        ReportDialog(parent=self).exec()

    def _do_backup(self) -> None:
        BackupDialog(parent=self).exec()

    def _do_manage_users(self) -> None:
        UserManagementDialog(parent=self).exec()

    def _do_profile(self) -> None:
        ProfileDialog(parent=self).exec()

    def _do_logout(self) -> None:
        reply = QMessageBox.question(
            self,
            "Log Out",
            "Are you sure you want to log out?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        session.clear()
        self.close()

        # Re-show login screen without restarting the whole process
        from app.ui.login_dialog import LoginDialog

        login = LoginDialog()

        if login.exec() == LoginDialog.DialogCode.Accepted:
            new_window = MainWindow()
            new_window.show()

            # Keep reference so the window isn't garbage-collected
            QApplication.instance()._main_window = new_window

    # ── Field helpers ─────────────────────────────────────────────────────────

    def _populate_patient_fields(self, p: Patient) -> None:
        self._f_lp.setText(p.lp_number)
        self._f_firstname.setText(p.first_name)
        self._f_surname.setText(p.surname)
        self._f_gender.setText(p.gender)
        self._f_dob.setText(str(p.date_of_birth))
        self._f_id.setText(p.id_or_passport_number or "—")
        self._f_coll_date.setText(
            str(p.collection_date) if p.collection_date else "—"
        )
        self._f_coll_time.setText(
            p.collection_time.strftime("%H:%M")
            if p.collection_time else "—"
        )
        self._f_email.setText(p.email or "—")
        self._f_contact.setText(p.contact_number or "—")

    def _clear_patient_fields(self) -> None:
        for f in [
            self._f_lp,
            self._f_firstname,
            self._f_surname,
            self._f_gender,
            self._f_dob,
            self._f_id,
            self._f_coll_date,
            self._f_coll_time,
            self._f_email,
            self._f_contact,
        ]:
            f.clear()

    def _populate_histology_fields(self, r: HistologyRecord) -> None:
        _set_combo(self._f_specimen, r.specimen_type)
        self._f_blocks.setValue(r.number_of_blocks)
        _set_combo(self._f_cassette, r.cassette_colour)
        _set_combo(self._f_block_colour, r.block_colour)
        self._f_tech_scribe.setText(r.tech_scribe_initials)
        self._f_vip.setText(r.vip_number)
        _set_combo(self._f_status, r.initial_status)
        self._f_tech.setText(r.grossing_technician)
        self._f_embed_tech.setText(r.embedding_technician)
        self._f_microtomy_tech.setText(r.microtomy_technician)
        self._populate_audit_labels(r)

    def _clear_histology_fields(self) -> None:
        self._f_specimen.setCurrentIndex(0)
        self._f_blocks.setValue(0)
        self._f_cassette.setCurrentIndex(0)
        self._f_block_colour.setCurrentIndex(0)
        self._f_tech_scribe.clear()
        self._f_vip.clear()
        self._f_status.setCurrentIndex(0)
        self._f_tech.clear()
        self._f_embed_tech.clear()
        self._f_microtomy_tech.clear()

        for lbl in [
            self._lbl_created_by,
            self._lbl_created_at,
            self._lbl_updated_by,
            self._lbl_updated_at,
        ]:
            lbl.setText("—")

    def _populate_audit_labels(self, r: HistologyRecord) -> None:
        self._lbl_created_by.setText(r.created_by or "—")
        self._lbl_created_at.setText(_fmt_dt(r.created_at))
        self._lbl_updated_by.setText(r.updated_by or "—")
        self._lbl_updated_at.setText(_fmt_dt(r.updated_at))

    def _set_histology_enabled(self, enabled: bool) -> None:
        for w in [
            self._f_specimen,
            self._f_blocks,
            self._f_cassette,
            self._f_block_colour,
            self._f_tech_scribe,
            self._f_vip,
            self._f_status,
            self._f_tech,
            self._f_embed_tech,
            self._f_microtomy_tech,
            self._save_btn,
            self._audit_btn,
        ]:
            w.setEnabled(enabled)

    def _status(self, msg: str, error: bool = False) -> None:
        bar = self.statusBar()
        bar.showMessage(msg)

        bar.setStyleSheet(
            "background-color: #AA0000; color: #FFFFFF; font-weight: 700; "
            "border-top: 2px solid #000000;"
            if error else
            "background-color: #1B4F8A; color: #FFFFFF; font-weight: 700; "
            "border-top: 2px solid #000000;"
        )