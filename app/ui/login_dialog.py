"""
Login screen — Lancet Histology LIS.
Phase 5: shown once at app startup, before MainWindow ever opens.
On success, calls session.set_current_user() and accepts the dialog.
"""
from app.version import APP_VERSION
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from app import session
from app.auth.auth_service import AuthService, AuthenticationError

STYLE = """
    QDialog, QWidget {
        background-color: #F0F2F5;
        font-family: 'Segoe UI', Arial, sans-serif;
        font-size: 13px;
        font-weight: 600;
        color: #0A0A0A;
    }
    QLineEdit {
        background-color: #FFFFFF;
        border: 2px solid #000000;
        border-radius: 0px;
        padding: 8px 10px;
        font-size: 14px;
        font-weight: 700;
    }
    QLineEdit:focus {
        border: 2px solid #1B4F8A;
    }
    QLabel#field_label {
        font-weight: 800;
        font-size: 12px;
        letter-spacing: 0.5px;
        text-transform: uppercase;
        color: #0A0A0A;
    }
    QLabel#error_label {
        color: #AA0000;
        font-weight: 800;
        font-size: 12px;
        background-color: #FCE4E4;
        border: 1px solid #AA0000;
        padding: 8px 10px;
    }
"""

LOGIN_BTN_STYLE = """
    QPushButton {
        background-color: #1B4F8A;
        color: #FFFFFF;
        border: 2px solid #000000;
        border-radius: 0px;
        padding: 10px 0px;
        font-weight: 800;
        font-size: 14px;
        letter-spacing: 0.5px;
    }
    QPushButton:hover   { background-color: #154078; }
    QPushButton:pressed { background-color: #0F3060; }
"""


class LoginDialog(QDialog):

    def __init__(self) -> None:
        super().__init__()
        self._auth = AuthService()

        self.setWindowTitle("Login — Lancet Histology LIS")
        self.setFixedSize(440, 460)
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
        v.setContentsMargins(36, 28, 36, 28)
        v.setSpacing(14)

        # Error banner — hidden until a login attempt fails
        self._error_label = QLabel("")
        self._error_label.setObjectName("error_label")
        self._error_label.setWordWrap(True)
        self._error_label.hide()
        v.addWidget(self._error_label)

        user_lbl = QLabel("Username")
        user_lbl.setObjectName("field_label")
        self._username_input = QLineEdit()
        self._username_input.setFixedHeight(40)
        self._username_input.setPlaceholderText("Enter your username")
        self._username_input.returnPressed.connect(self._focus_password)

        pass_lbl = QLabel("Password")
        pass_lbl.setObjectName("field_label")
        self._password_input = QLineEdit()
        self._password_input.setFixedHeight(40)
        self._password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._password_input.setPlaceholderText("Enter your password")
        self._password_input.returnPressed.connect(self._do_login)

        show_row = QHBoxLayout()
        show_row.addStretch()
        self._show_pw_btn = QPushButton("SHOW")
        self._show_pw_btn.setCheckable(True)
        self._show_pw_btn.setFixedSize(60, 26)
        self._show_pw_btn.setStyleSheet(
            "QPushButton { background-color: #D0D5DC; border: 1px solid #000000; "
            "font-size: 10px; font-weight: 800; }"
            "QPushButton:checked { background-color: #1B4F8A; color: #FFFFFF; }"
        )
        self._show_pw_btn.toggled.connect(self._toggle_password_visibility)
        show_row.addWidget(self._show_pw_btn)

        v.addWidget(user_lbl)
        v.addWidget(self._username_input)
        v.addWidget(pass_lbl)
        v.addWidget(self._password_input)
        v.addLayout(show_row)

        v.addSpacing(8)

        self._login_btn = QPushButton("LOG IN")
        self._login_btn.setStyleSheet(LOGIN_BTN_STYLE)
        self._login_btn.setFixedHeight(46)
        self._login_btn.clicked.connect(self._do_login)
        v.addWidget(self._login_btn)

        v.addStretch()

        footer = QLabel(f"Lancet Histology LIS  v{APP_VERSION}  |  Authorised personnel only")
        footer.setStyleSheet("color: #777777; font-size: 10px; font-weight: 600;")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(footer)

        root.addWidget(body, stretch=1)

    def _build_header(self) -> QWidget:
        w = QWidget()
        w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        w.setStyleSheet("background-color: #1B4F8A;")
        w.setFixedHeight(90)
        w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        v.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title = QLabel("LANCET HISTOLOGY LIS")
        title.setStyleSheet(
            "color: #FFFFFF; font-size: 18px; font-weight: 800; "
            "letter-spacing: 1px; background-color: transparent; border: none;"
        )
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        sub = QLabel("Histology Department")
        sub.setStyleSheet(
            "color: #A8CBEE; font-size: 12px; font-weight: 700; "
            "background-color: transparent; border: none;"
        )
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)

        v.addWidget(title)
        v.addWidget(sub)
        return w

    # ── Behaviour ────────────────────────────────────────────────────────────

    def _focus_password(self) -> None:
        self._password_input.setFocus()

    def _toggle_password_visibility(self, checked: bool) -> None:
        self._password_input.setEchoMode(
            QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        )

    def _do_login(self) -> None:
        username = self._username_input.text()
        password = self._password_input.text()

        try:
            user = self._auth.login(username, password)
        except AuthenticationError as exc:
            self._show_error(str(exc))
            self._password_input.clear()
            self._password_input.setFocus()
            return

        session.set_current_user(user)
        self.accept()

    def _show_error(self, message: str) -> None:
        self._error_label.setText(message)
        self._error_label.show()