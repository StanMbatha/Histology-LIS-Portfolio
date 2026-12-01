"""
User Profile & Change Password — Lancet Histology LIS.
Phase 9: accessible via the header badge dropdown for all users.

Shows read-only account information and allows password change.
Password rules: min 8 chars, at least one uppercase, one lowercase,
one number. Username, role, and full name are not editable here —
those are controlled by admins via User Management (Phase 7).
"""

import re
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QFormLayout, QFrame, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPushButton,
    QSizePolicy, QVBoxLayout, QWidget,
)

from app import session
from app.auth.password import hash_password, verify_password
from app.db.repositories.user_repo import UserRepository

# ── Password rules ────────────────────────────────────────────────────────────

def _check_password_strength(password: str) -> tuple[bool, str]:
    """
    Returns (True, "") if the password meets all rules, or
    (False, reason) listing what is missing.
    Rules: min 8 chars, at least one uppercase, one lowercase, one digit.
    """
    errors = []
    if len(password) < 8:
        errors.append("at least 8 characters")
    if not re.search(r"[A-Z]", password):
        errors.append("at least one uppercase letter (A-Z)")
    if not re.search(r"[a-z]", password):
        errors.append("at least one lowercase letter (a-z)")
    if not re.search(r"[0-9]", password):
        errors.append("at least one number (0-9)")
    if errors:
        return False, "Password must contain " + ", ".join(errors) + "."
    return True, ""

# ── Styles ────────────────────────────────────────────────────────────────────

DIALOG_STYLE = """
    QDialog, QWidget {
        background-color: #F0F2F5;
        font-family: 'Segoe UI', Arial, sans-serif;
        font-size: 13px; font-weight: 600; color: #0A0A0A;
    }
    QLineEdit {
        background-color: #FFFFFF;
        border: 2px solid #000000; border-radius: 0px;
        padding: 7px 10px; font-size: 13px; font-weight: 700;
        min-height: 32px;
    }
    QLineEdit:focus { border: 2px solid #1B4F8A; }
    QLineEdit[readOnly="true"] {
        background-color: #E8ECF0; border: 1px solid #AAAAAA;
        color: #3A3A3A;
    }
    QLabel#section_title {
        font-size: 11px; font-weight: 800; letter-spacing: 1px;
        color: #555555; padding-top: 6px;
    }
    QLabel#info_value {
        font-size: 13px; font-weight: 700; color: #0A0A0A;
        padding: 7px 10px;
        background-color: #E8ECF0; border: 1px solid #AAAAAA;
        min-height: 32px;
    }
    QLabel#role_badge_admin {
        font-size: 11px; font-weight: 800; color: #FFFFFF;
        background-color: #1B4F8A; padding: 4px 12px;
        border-radius: 3px;
    }
    QLabel#role_badge_staff {
        font-size: 11px; font-weight: 800; color: #FFFFFF;
        background-color: #2E7D4E; padding: 4px 12px;
        border-radius: 3px;
    }
    QLabel#status_active {
        font-size: 11px; font-weight: 800; color: #2E7D4E;
    }
    QLabel#error_banner {
        background-color: #FCE4E4; color: #AA0000;
        border: 1px solid #AA0000; padding: 8px 10px;
        font-weight: 700; font-size: 12px;
    }
    QLabel#success_banner {
        background-color: #E4F4EC; color: #1A6A3A;
        border: 1px solid #2E7D4E; padding: 8px 10px;
        font-weight: 700; font-size: 12px;
    }
    #divider {
        background-color: #000000;
        max-height: 2px; min-height: 2px; border: none;
    }
"""

def _make_btn(label: str, colour: str, min_width: int = 140) -> QPushButton:
    shades = {
        "#1B4F8A": ("#154078", "#0F3060"),
        "#2E7D4E": ("#236040", "#1A4A30"),
        "#3A3A3A": ("#222222", "#000000"),
    }
    h, p = shades.get(colour, ("#333", "#111"))
    btn = QPushButton(label)
    btn.setFixedHeight(40)
    btn.setMinimumWidth(min_width)
    btn.setStyleSheet(f"""
        QPushButton {{
            background-color: {colour}; color: #FFFFFF;
            border: 2px solid #000000; border-radius: 0px;
            padding: 8px 20px; font-weight: 800; font-size: 13px;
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

class ProfileDialog(QDialog):

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._user  = session.get_current_user()
        self._repo  = UserRepository()

        self.setWindowTitle("My Profile — Lancet Histology LIS")
        self.setFixedWidth(460)
        self.setModal(True)

        self._build_ui()
        self.setStyleSheet(DIALOG_STYLE)
        self._load_account_info()

    # ── UI ────────────────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_title_bar())

        body = QWidget()
        body.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        body.setStyleSheet("background-color: #F0F2F5;")
        v = QVBoxLayout(body)
        v.setContentsMargins(28, 20, 28, 24)
        v.setSpacing(6)

        # ── Account Information ───────────────────────────────────────────────
        sec1 = QLabel("ACCOUNT INFORMATION")
        sec1.setObjectName("section_title")
        v.addWidget(sec1)

        info_form = QFormLayout()
        info_form.setVerticalSpacing(6)
        info_form.setHorizontalSpacing(16)
        info_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self._lbl_fullname = QLabel()
        self._lbl_fullname.setObjectName("info_value")

        self._lbl_username = QLabel()
        self._lbl_username.setObjectName("info_value")

        self._role_badge = QLabel()

        self._lbl_status = QLabel("ACTIVE")
        self._lbl_status.setObjectName("status_active")

        self._lbl_created = QLabel()
        self._lbl_created.setObjectName("info_value")

        info_form.addRow("Full Name:",  self._lbl_fullname)
        info_form.addRow("Username:",   self._lbl_username)
        info_form.addRow("Role:",       self._role_badge)
        info_form.addRow("Status:",     self._lbl_status)
        info_form.addRow("Created:",    self._lbl_created)
        v.addLayout(info_form)
        v.addSpacing(16)

        # ── Divider ───────────────────────────────────────────────────────────
        div = QFrame()
        div.setObjectName("divider")
        div.setFrameShape(QFrame.Shape.HLine)
        v.addWidget(div)
        v.addSpacing(10)

        # ── Change Password ───────────────────────────────────────────────────
        sec2 = QLabel("CHANGE PASSWORD")
        sec2.setObjectName("section_title")
        v.addWidget(sec2)

        # Feedback banner — hidden until needed
        self._feedback = QLabel()
        self._feedback.setWordWrap(True)
        self._feedback.hide()
        v.addWidget(self._feedback)

        pw_form = QFormLayout()
        pw_form.setVerticalSpacing(8)
        pw_form.setHorizontalSpacing(16)
        pw_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self._f_current = QLineEdit()
        self._f_current.setEchoMode(QLineEdit.EchoMode.Password)
        self._f_current.setPlaceholderText("Enter your current password")

        self._f_new = QLineEdit()
        self._f_new.setEchoMode(QLineEdit.EchoMode.Password)
        self._f_new.setPlaceholderText("Min 8 chars, upper, lower, number")

        self._f_confirm = QLineEdit()
        self._f_confirm.setEchoMode(QLineEdit.EchoMode.Password)
        self._f_confirm.setPlaceholderText("Repeat new password")

        pw_form.addRow("Current Password:", self._f_current)
        pw_form.addRow("New Password:",     self._f_new)
        pw_form.addRow("Confirm Password:", self._f_confirm)
        v.addLayout(pw_form)
        v.addSpacing(16)

        # ── Buttons ───────────────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        close_btn  = _make_btn("CLOSE",           "#3A3A3A", 100)
        change_btn = _make_btn("CHANGE PASSWORD", "#1B4F8A", 180)
        close_btn.clicked.connect(self.reject)
        change_btn.clicked.connect(self._do_change_password)
        btn_row.addWidget(close_btn)
        btn_row.addStretch()
        btn_row.addWidget(change_btn)
        v.addLayout(btn_row)

        root.addWidget(body, stretch=1)

    def _build_title_bar(self) -> QWidget:
        w = QWidget()
        w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        w.setStyleSheet(
            "background-color: #1B4F8A; border-bottom: 3px solid #000000;"
        )
        w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        w.setFixedHeight(72)

        v = QVBoxLayout(w)
        v.setContentsMargins(20, 12, 20, 12)
        v.setSpacing(3)

        title = QLabel("MY PROFILE")
        title.setStyleSheet(
            "color: #FFFFFF; font-size: 16px; font-weight: 800; "
            "letter-spacing: 1px; background-color: transparent; border: none;"
        )
        sub = QLabel(f"{self._user.full_name}  —  {self._user.role.upper()}")
        sub.setStyleSheet(
            "color: #D0E8FF; font-size: 12px; font-weight: 700; "
            "background-color: transparent; border: none;"
        )
        v.addWidget(title)
        v.addWidget(sub)
        return w

    # ── Load account info ─────────────────────────────────────────────────────

    def _load_account_info(self) -> None:
        record = self._repo.get_by_username(self._user.username)

        self._lbl_fullname.setText(self._user.full_name)
        self._lbl_username.setText(self._user.username)

        role = self._user.role
        self._role_badge.setText(role.upper())
        self._role_badge.setObjectName(
            "role_badge_admin" if role == "admin" else "role_badge_staff"
        )
        self._role_badge.setStyleSheet(
            "font-size: 11px; font-weight: 800; color: #FFFFFF; "
            f"background-color: {'#1B4F8A' if role == 'admin' else '#2E7D4E'}; "
            "padding: 4px 12px; border-radius: 3px;"
        )

        created = ""
        if record and record.get("created_at"):
            created = record["created_at"][:10]
        self._lbl_created.setText(created or "—")

    # ── Password change ───────────────────────────────────────────────────────

    def _do_change_password(self) -> None:
        self._feedback.hide()

        current = self._f_current.text()
        new_pw  = self._f_new.text()
        confirm = self._f_confirm.text()

        # Step 1 — all fields filled
        if not current or not new_pw or not confirm:
            self._show_error("Please fill in all three password fields.")
            return

        # Step 2 — verify current password
        record = self._repo.get_by_username(self._user.username)
        if not record or not verify_password(current, record["password_hash"]):
            self._show_error(
                "Current password is incorrect. Please try again."
            )
            self._f_current.clear()
            self._f_current.setFocus()
            return

        # Step 3 — new password must differ from current
        if current == new_pw:
            self._show_error(
                "New password must be different from your current password."
            )
            self._f_new.clear()
            self._f_confirm.clear()
            self._f_new.setFocus()
            return

        # Step 4 — strength check
        ok, reason = _check_password_strength(new_pw)
        if not ok:
            self._show_error(reason)
            self._f_new.clear()
            self._f_confirm.clear()
            self._f_new.setFocus()
            return

        # Step 5 — confirmation must match
        if new_pw != confirm:
            self._show_error(
                "New password and confirmation do not match. Please try again."
            )
            self._f_confirm.clear()
            self._f_confirm.setFocus()
            return

        # All checks passed — update
        self._repo.set_password(self._user.username, hash_password(new_pw))
        self._f_current.clear()
        self._f_new.clear()
        self._f_confirm.clear()
        self._show_success("Password changed successfully.")

    def _show_error(self, msg: str) -> None:
        self._feedback.setText(msg)
        self._feedback.setObjectName("error_banner")
        self._feedback.setStyleSheet(
            "background-color: #FCE4E4; color: #AA0000; "
            "border: 1px solid #AA0000; padding: 8px 10px; "
            "font-weight: 700; font-size: 12px;"
        )
        self._feedback.show()

    def _show_success(self, msg: str) -> None:
        self._feedback.setText(msg)
        self._feedback.setObjectName("success_banner")
        self._feedback.setStyleSheet(
            "background-color: #E4F4EC; color: #1A6A3A; "
            "border: 1px solid #2E7D4E; padding: 8px 10px; "
            "font-weight: 700; font-size: 12px;"
        )
        self._feedback.show()