"""
First-run Administrator setup — Lancet Histology LIS.
Phase 10: on a packaged .exe there is no Python available to run
create_admin.py on each hospital workstation. This dialog is shown
automatically, before the normal login screen, ONLY when the
database has zero user accounts — i.e. a genuinely fresh install.
After one admin exists, this dialog never appears again; all further
accounts are created through User Management (Phase 7).
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from app.auth.password import hash_password
from app.db.repositories.user_repo import UserRepository
from app.version import APP_NAME, APP_VERSION

STYLE = """
    QDialog, QWidget {
        background-color: #F0F2F5;
        font-family: 'Segoe UI', Arial, sans-serif;
        font-size: 13px; font-weight: 600; color: #0A0A0A;
    }
    QLineEdit {
        background-color: #FFFFFF; border: 2px solid #000000;
        border-radius: 0px; padding: 8px 10px;
        font-size: 14px; font-weight: 700;
    }
    QLineEdit:focus { border: 2px solid #2E7D4E; }
    QLabel#field_label {
        font-weight: 800; font-size: 12px; letter-spacing: 0.5px;
        text-transform: uppercase; color: #0A0A0A;
    }
    QLabel#error_label {
        color: #AA0000; font-weight: 800; font-size: 12px;
        background-color: #FCE4E4; border: 1px solid #AA0000;
        padding: 8px 10px;
    }
    QLabel#notice_label {
        color: #1A6A3A; font-weight: 700; font-size: 12px;
        background-color: #E4F4EC; border: 1px solid #2E7D4E;
        padding: 8px 10px;
    }
"""

CREATE_BTN_STYLE = """
    QPushButton {
        background-color: #2E7D4E; color: #FFFFFF;
        border: 2px solid #000000; border-radius: 0px;
        padding: 10px 0px; font-weight: 800; font-size: 14px;
    }
    QPushButton:hover   { background-color: #236040; }
    QPushButton:pressed { background-color: #1A4A30; }
"""


class FirstRunDialog(QDialog):
    """Returns Accepted only once an admin account has actually been created."""

    def __init__(self) -> None:
        super().__init__()
        self._repo = UserRepository()

        self.setWindowTitle(f"First-Time Setup — {APP_NAME}")
        self.setFixedSize(460, 500)
        self.setModal(True)

        self._build_ui()
        self.setStyleSheet(STYLE)
        self._username_input.setFocus()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_header())

        body = QWidget()
        v = QVBoxLayout(body)
        v.setContentsMargins(36, 24, 36, 24)
        v.setSpacing(12)

        notice = QLabel(
            "No administrator account exists yet. Create the first one "
            "below — this screen will not appear again after today."
        )
        notice.setObjectName("notice_label")
        notice.setWordWrap(True)
        v.addWidget(notice)

        self._error_label = QLabel("")
        self._error_label.setObjectName("error_label")
        self._error_label.setWordWrap(True)
        self._error_label.hide()
        v.addWidget(self._error_label)

        form = QFormLayout()
        form.setVerticalSpacing(10)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self._f_fullname = QLineEdit()
        self._f_fullname.setPlaceholderText("e.g. Melusi Mbatha")

        self._username_input = QLineEdit()
        self._username_input.setPlaceholderText("e.g. mmbatha")

        self._f_password = QLineEdit()
        self._f_password.setEchoMode(QLineEdit.EchoMode.Password)
        self._f_password.setPlaceholderText("Minimum 8 characters")

        self._f_confirm = QLineEdit()
        self._f_confirm.setEchoMode(QLineEdit.EchoMode.Password)
        self._f_confirm.setPlaceholderText("Repeat password")

        form.addRow("Full Name:", self._f_fullname)
        form.addRow("Username:",  self._username_input)
        form.addRow("Password:",  self._f_password)
        form.addRow("Confirm:",   self._f_confirm)
        v.addLayout(form)

        v.addStretch()

        self._create_btn = QPushButton("CREATE ADMINISTRATOR ACCOUNT")
        self._create_btn.setStyleSheet(CREATE_BTN_STYLE)
        self._create_btn.setFixedHeight(46)
        self._create_btn.clicked.connect(self._do_create)
        v.addWidget(self._create_btn)

        root.addWidget(body, stretch=1)

    def _build_header(self) -> QWidget:
        w = QWidget()
        w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        w.setStyleSheet("background-color: #1B4F8A;")
        w.setFixedHeight(80)
        w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        v = QVBoxLayout(w)
        v.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.setSpacing(2)
        title = QLabel("FIRST-TIME SETUP")
        title.setStyleSheet(
            "color: #FFFFFF; font-size: 17px; font-weight: 800; "
            "letter-spacing: 1px; background-color: transparent;"
        )
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub = QLabel(f"{APP_NAME}  v{APP_VERSION}")
        sub.setStyleSheet(
            "color: #A8CBEE; font-size: 11px; font-weight: 700; "
            "background-color: transparent;"
        )
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(title)
        v.addWidget(sub)
        return w

    def _do_create(self) -> None:
        full_name = self._f_fullname.text().strip()
        username  = self._username_input.text().strip().lower()
        password  = self._f_password.text()
        confirm   = self._f_confirm.text()

        if not full_name or not username:
            self._show_error("Full name and username are both required.")
            return
        if len(password) < 8:
            self._show_error("Password must be at least 8 characters.")
            return
        if password != confirm:
            self._show_error("Password and confirmation do not match.")
            return
        if self._repo.username_exists(username):
            self._show_error(f"'{username}' is already in use.")
            return

        self._repo.create_user(
            username=username,
            password_hash=hash_password(password),
            full_name=full_name,
            role="admin",
        )
        QMessageBox.information(
            self, "Account Created",
            f"Administrator account '{username}' has been created.\n"
            "You can now log in."
        )
        self.accept()

    def _show_error(self, message: str) -> None:
        self._error_label.setText(message)
        self._error_label.show()