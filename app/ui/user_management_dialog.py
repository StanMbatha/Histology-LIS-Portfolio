"""
User Management Dialog — Lancet Histology LIS.
Phase 7: admin-only screen for creating, editing, disabling/enabling
accounts and resetting passwords.

Safety rules enforced here (not just in the UI):
- An admin cannot disable their own account.
- An admin cannot demote themselves if they are the last active admin.
- There must always be at least one active admin account.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QFormLayout, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QMessageBox, QPushButton,
    QComboBox, QSizePolicy, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

from app import session
from app.auth.password import hash_password
from app.db.repositories.user_repo import UserRepository

# ── Stylesheets ───────────────────────────────────────────────────────────────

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
        color: #0A0A0A;
        selection-background-color: #D6E4F0;
        selection-color: #0A0A0A;
    }
    QTableWidget::item {
        padding: 6px 10px;
        border-bottom: 1px solid #000000;
    }
    QHeaderView::section {
        background-color: #0A0A0A;
        color: #FFFFFF;
        font-weight: 800;
        font-size: 12px;
        letter-spacing: 0.5px;
        padding: 8px 10px;
        border: none;
        border-right: 1px solid #444444;
    }
    QLineEdit, QComboBox {
        background-color: #FFFFFF;
        border: 2px solid #000000;
        border-radius: 0px;
        padding: 6px 10px;
        font-size: 13px;
        font-weight: 700;
        min-height: 32px;
    }
    QLineEdit:focus, QComboBox:focus {
        border: 2px solid #1B4F8A;
    }
    QComboBox::drop-down {
        border-left: 1px solid #000000;
        width: 24px;
    }
    QLabel#field_label {
        font-weight: 800;
        font-size: 12px;
        color: #0A0A0A;
    }
    QLabel#status_active {
        color: #2E7D4E;
        font-weight: 800;
    }
    QLabel#status_disabled {
        color: #AA0000;
        font-weight: 800;
    }
"""

def _btn_style(colour: str) -> str:
    shades = {
        "#1B4F8A": ("#154078", "#0F3060"),
        "#2E7D4E": ("#236040", "#1A4A30"),
        "#AA0000": ("#880000", "#660000"),
        "#3A3A3A": ("#222222", "#000000"),
        "#5A3A8A": ("#4A2A7A", "#3A1A6A"),
    }
    hover, pressed = shades.get(colour, ("#333", "#111"))
    return f"""
        QPushButton {{
            background-color: {colour};
            color: #FFFFFF;
            border: 2px solid #000000;
            border-radius: 0px;
            padding: 7px 20px;
            font-weight: 800;
            font-size: 12px;
        }}
        QPushButton:hover   {{ background-color: {hover}; }}
        QPushButton:pressed {{ background-color: {pressed}; }}
        QPushButton:disabled {{
            background-color: #B0B0B0;
            color: #E8E8E8;
            border: 2px solid #888888;
        }}
    """

CLOSE_STYLE = _btn_style("#1B4F8A")

# ── Table columns ─────────────────────────────────────────────────────────────

COLUMNS = ["Username", "Full Name", "Role", "Status", "Created At"]
COL_W   = [18, 28, 10, 10, 24]

# ── Helpers ───────────────────────────────────────────────────────────────────

def _cell(text: str, centre: bool = False) -> QTableWidgetItem:
    item = QTableWidgetItem(str(text) if text else "—")
    if centre:
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
    return item


def _fmt_ts(iso: str) -> str:
    if not iso:
        return "—"
    return iso.split("+")[0].replace("T", "  ") + "  (SAST)"


def _count_active_admins(repo: UserRepository) -> int:
    return sum(
        1 for u in repo.get_all()
        if u["role"] == "admin" and u["is_active"]
    )

# ── Inner form dialog (shared by New User and Edit) ───────────────────────────

class _UserFormDialog(QDialog):
    """
    Small form for creating or editing a user account.
    Pass existing=None for a new user, or a user dict for editing.
    """

    def __init__(self, parent=None, existing: dict = None) -> None:
        super().__init__(parent)
        self._existing = existing
        self._repo = UserRepository()
        self._is_edit = existing is not None

        self.setWindowTitle("Edit User" if self._is_edit else "New User")
        self.setFixedWidth(400)
        self.setModal(True)
        self._build_ui()
        self.setStyleSheet(DIALOG_STYLE)

        if self._is_edit:
            self._populate()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Title bar
        hdr = QWidget()
        hdr.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        hdr.setStyleSheet(
            "background-color: #1B4F8A; border-bottom: 3px solid #000000;"
        )
        hdr.setFixedHeight(56)
        hdr.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        hdr_layout = QVBoxLayout(hdr)
        hdr_layout.setContentsMargins(20, 10, 20, 10)
        title_lbl = QLabel("EDIT USER" if self._is_edit else "NEW USER")
        title_lbl.setStyleSheet(
            "color: #FFFFFF; font-size: 15px; font-weight: 800; "
            "background-color: transparent; border: none;"
        )
        hdr_layout.addWidget(title_lbl)
        root.addWidget(hdr)

        body = QWidget()
        v = QVBoxLayout(body)
        v.setContentsMargins(24, 20, 24, 20)
        v.setSpacing(12)

        form = QFormLayout()
        form.setVerticalSpacing(10)
        form.setHorizontalSpacing(16)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self._f_username = QLineEdit()
        self._f_username.setPlaceholderText("e.g. jsmith")
        if self._is_edit:
            self._f_username.setReadOnly(True)
            self._f_username.setStyleSheet(
                "background-color: #E8ECF0; border: 1px solid #AAAAAA; "
                "padding: 6px 10px; font-weight: 700;"
            )

        self._f_fullname = QLineEdit()
        self._f_fullname.setPlaceholderText("e.g. John Smith")

        self._f_role = QComboBox()
        self._f_role.addItems(["staff", "admin"])

        form.addRow("Username:", self._f_username)
        form.addRow("Full Name:", self._f_fullname)
        form.addRow("Role:", self._f_role)

        if not self._is_edit:
            self._f_password = QLineEdit()
            self._f_password.setEchoMode(QLineEdit.EchoMode.Password)
            self._f_password.setPlaceholderText("Minimum 8 characters")

            self._f_confirm = QLineEdit()
            self._f_confirm.setEchoMode(QLineEdit.EchoMode.Password)
            self._f_confirm.setPlaceholderText("Repeat password")

            form.addRow("Password:", self._f_password)
            form.addRow("Confirm:", self._f_confirm)

        v.addLayout(form)
        v.addSpacing(8)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        cancel_btn = QPushButton("CANCEL")
        cancel_btn.setStyleSheet(_btn_style("#3A3A3A"))
        cancel_btn.setFixedHeight(38)
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton("SAVE")
        save_btn.setStyleSheet(_btn_style("#2E7D4E"))
        save_btn.setFixedHeight(38)
        save_btn.setMinimumWidth(100)
        save_btn.clicked.connect(self._do_save)

        btn_row.addWidget(cancel_btn)
        btn_row.addSpacing(8)
        btn_row.addWidget(save_btn)
        v.addLayout(btn_row)

        root.addWidget(body)

    def _populate(self) -> None:
        self._f_username.setText(self._existing["username"])
        self._f_fullname.setText(self._existing["full_name"])
        idx = self._f_role.findText(self._existing["role"])
        self._f_role.setCurrentIndex(idx if idx >= 0 else 0)

    def _do_save(self) -> None:
        username  = self._f_username.text().strip().lower()
        full_name = self._f_fullname.text().strip()
        role      = self._f_role.currentText()

        if not username or not full_name:
            QMessageBox.warning(self, "Missing Fields",
                                "Username and Full Name are required.")
            return

        if not self._is_edit:
            password = self._f_password.text()
            confirm  = self._f_confirm.text()

            if len(password) < 8:
                QMessageBox.warning(self, "Weak Password",
                                    "Password must be at least 8 characters.")
                return
            if password != confirm:
                QMessageBox.warning(self, "Password Mismatch",
                                    "The two passwords do not match.")
                return
            if self._repo.username_exists(username):
                QMessageBox.warning(self, "Username Taken",
                                    f"'{username}' is already in use.")
                return

            self._repo.create_user(
                username=username,
                password_hash=hash_password(password),
                full_name=full_name,
                role=role,
            )

        else:
            # Safety: prevent last active admin from being demoted
            current_role = self._existing["role"]
            if current_role == "admin" and role == "staff":
                if _count_active_admins(self._repo) <= 1:
                    QMessageBox.warning(
                        self, "Cannot Demote",
                        "This is the last active admin account. "
                        "Promote another user to admin first."
                    )
                    return

            with __import__("app.db.connection", fromlist=["get_connection"]).get_connection() as conn:
                conn.execute(
                    "UPDATE users SET full_name = ?, role = ? WHERE username = ?",
                    (full_name, role, username),
                )

        self.accept()


# ── Reset Password dialog ─────────────────────────────────────────────────────

class _ResetPasswordDialog(QDialog):

    def __init__(self, username: str, parent=None) -> None:
        super().__init__(parent)
        self._username = username
        self._repo = UserRepository()

        self.setWindowTitle(f"Reset Password — {username}")
        self.setFixedWidth(380)
        self.setModal(True)
        self._build_ui()
        self.setStyleSheet(DIALOG_STYLE)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        hdr = QWidget()
        hdr.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        hdr.setStyleSheet(
            "background-color: #5A3A8A; border-bottom: 3px solid #000000;"
        )
        hdr.setFixedHeight(56)
        hdr.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        hdr_v = QVBoxLayout(hdr)
        hdr_v.setContentsMargins(20, 10, 20, 10)
        lbl = QLabel(f"RESET PASSWORD — {self._username.upper()}")
        lbl.setStyleSheet(
            "color: #FFFFFF; font-size: 14px; font-weight: 800; "
            "background-color: transparent; border: none;"
        )
        hdr_v.addWidget(lbl)
        root.addWidget(hdr)

        body = QWidget()
        v = QVBoxLayout(body)
        v.setContentsMargins(24, 20, 24, 20)
        v.setSpacing(12)

        form = QFormLayout()
        form.setVerticalSpacing(10)
        form.setHorizontalSpacing(16)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self._f_new = QLineEdit()
        self._f_new.setEchoMode(QLineEdit.EchoMode.Password)
        self._f_new.setPlaceholderText("Minimum 8 characters")

        self._f_confirm = QLineEdit()
        self._f_confirm.setEchoMode(QLineEdit.EchoMode.Password)
        self._f_confirm.setPlaceholderText("Repeat new password")

        form.addRow("New Password:", self._f_new)
        form.addRow("Confirm:", self._f_confirm)
        v.addLayout(form)
        v.addSpacing(8)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        cancel_btn = QPushButton("CANCEL")
        cancel_btn.setStyleSheet(_btn_style("#3A3A3A"))
        cancel_btn.setFixedHeight(38)
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton("RESET")
        save_btn.setStyleSheet(_btn_style("#5A3A8A"))
        save_btn.setFixedHeight(38)
        save_btn.setMinimumWidth(100)
        save_btn.clicked.connect(self._do_reset)

        btn_row.addWidget(cancel_btn)
        btn_row.addSpacing(8)
        btn_row.addWidget(save_btn)
        v.addLayout(btn_row)

        root.addWidget(body)

    def _do_reset(self) -> None:
        pw  = self._f_new.text()
        cpw = self._f_confirm.text()

        if len(pw) < 8:
            QMessageBox.warning(self, "Weak Password",
                                "Password must be at least 8 characters.")
            return
        if pw != cpw:
            QMessageBox.warning(self, "Password Mismatch",
                                "The two passwords do not match.")
            return

        self._repo.set_password(self._username, hash_password(pw))
        self.accept()


# ── Main User Management dialog ───────────────────────────────────────────────

class UserManagementDialog(QDialog):

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._repo = UserRepository()
        self._current_admin = session.get_current_user().username

        self.setWindowTitle("User Management — Lancet Histology LIS")
        self.setMinimumSize(860, 560)
        self.resize(900, 580)
        self.setModal(True)

        self._build_ui()
        self.setStyleSheet(DIALOG_STYLE)
        self._load_users()

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_title_bar())

        body = QWidget()
        v = QVBoxLayout(body)
        v.setContentsMargins(16, 12, 16, 12)
        v.setSpacing(10)

        # Action buttons
        btn_bar = QHBoxLayout()
        self._btn_new      = QPushButton("NEW USER")
        self._btn_edit     = QPushButton("EDIT")
        self._btn_reset_pw = QPushButton("RESET PASSWORD")
        self._btn_toggle   = QPushButton("DISABLE")   # text changes dynamically

        self._btn_new.setStyleSheet(_btn_style("#2E7D4E"))
        self._btn_edit.setStyleSheet(_btn_style("#1B4F8A"))
        self._btn_reset_pw.setStyleSheet(_btn_style("#5A3A8A"))
        self._btn_toggle.setStyleSheet(_btn_style("#AA0000"))

        for btn in [self._btn_new, self._btn_edit,
                    self._btn_reset_pw, self._btn_toggle]:
            btn.setFixedHeight(36)

        self._btn_edit.setEnabled(False)
        self._btn_reset_pw.setEnabled(False)
        self._btn_toggle.setEnabled(False)

        self._btn_new.clicked.connect(self._do_new)
        self._btn_edit.clicked.connect(self._do_edit)
        self._btn_reset_pw.clicked.connect(self._do_reset_pw)
        self._btn_toggle.clicked.connect(self._do_toggle)

        btn_bar.addWidget(self._btn_new)
        btn_bar.addWidget(self._btn_edit)
        btn_bar.addWidget(self._btn_reset_pw)
        btn_bar.addWidget(self._btn_toggle)
        btn_bar.addStretch()
        v.addLayout(btn_bar)

        # User table
        self._table = QTableWidget()
        self._table.setColumnCount(len(COLUMNS))
        self._table.setHorizontalHeaderLabels(COLUMNS)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(True)
        self._table.setSortingEnabled(True)
        self._table.itemSelectionChanged.connect(self._on_selection_changed)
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

        title = QLabel("USER MANAGEMENT")
        title.setStyleSheet(
            "color: #FFFFFF; font-size: 16px; font-weight: 800; "
            "letter-spacing: 1px; background-color: transparent; border: none;"
        )
        sub = QLabel(
            f"Logged in as: {session.get_current_user().full_name} (ADMIN)"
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

        close_btn = QPushButton("CLOSE")
        close_btn.setStyleSheet(CLOSE_STYLE)
        close_btn.setFixedHeight(38)
        close_btn.setMinimumWidth(120)
        close_btn.clicked.connect(self.reject)
        h.addWidget(close_btn)
        return w

    # ── Data ─────────────────────────────────────────────────────────────────

    def _load_users(self) -> None:
        self._table.setSortingEnabled(False)
        users = self._repo.get_all()
        self._table.setRowCount(len(users))

        for r_idx, user in enumerate(users):
            is_active = bool(user["is_active"])
            status    = "Active" if is_active else "Disabled"

            items = [
                _cell(user["username"]),
                _cell(user["full_name"]),
                _cell(user["role"].capitalize(), centre=True),
                _cell(status, centre=True),
                _cell(_fmt_ts(user["created_at"])),
            ]

            # Store the full user dict on the first cell for retrieval
            items[0].setData(Qt.ItemDataRole.UserRole, user)

            # Colour disabled rows grey
            if not is_active:
                from PySide6.QtGui import QColor
                grey = QColor("#D0D0D0")
                for item in items:
                    item.setForeground(QColor("#777777"))

            for c_idx, item in enumerate(items):
                self._table.setItem(r_idx, c_idx, item)

        self._table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.setSortingEnabled(True)
        self._on_selection_changed()

    def _selected_user(self) -> dict | None:
        rows = self._table.selectedItems()
        if not rows:
            return None
        return self._table.item(rows[0].row(), 0).data(
            Qt.ItemDataRole.UserRole
        )

    # ── Selection handling ────────────────────────────────────────────────────

    def _on_selection_changed(self) -> None:
        user = self._selected_user()
        if user is None:
            self._btn_edit.setEnabled(False)
            self._btn_reset_pw.setEnabled(False)
            self._btn_toggle.setEnabled(False)
            return

        self._btn_edit.setEnabled(True)
        self._btn_reset_pw.setEnabled(True)

        is_active = bool(user["is_active"])
        is_self   = user["username"] == self._current_admin

        # Cannot disable yourself
        self._btn_toggle.setEnabled(not is_self)
        if is_active:
            self._btn_toggle.setText("DISABLE")
            self._btn_toggle.setStyleSheet(_btn_style("#AA0000"))
        else:
            self._btn_toggle.setText("ENABLE")
            self._btn_toggle.setStyleSheet(_btn_style("#2E7D4E"))

    # ── Actions ───────────────────────────────────────────────────────────────

    def _do_new(self) -> None:
        dlg = _UserFormDialog(parent=self, existing=None)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._load_users()

    def _do_edit(self) -> None:
        user = self._selected_user()
        if user is None:
            return
        dlg = _UserFormDialog(parent=self, existing=user)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._load_users()

    def _do_reset_pw(self) -> None:
        user = self._selected_user()
        if user is None:
            return
        dlg = _ResetPasswordDialog(username=user["username"], parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            QMessageBox.information(
                self, "Password Reset",
                f"Password for '{user['username']}' has been reset successfully."
            )

    def _do_toggle(self) -> None:
        user = self._selected_user()
        if user is None:
            return

        is_active = bool(user["is_active"])
        action    = "disable" if is_active else "enable"

        # Safety: cannot disable last active admin
        if is_active and user["role"] == "admin":
            if _count_active_admins(self._repo) <= 1:
                QMessageBox.warning(
                    self, "Cannot Disable",
                    "This is the last active admin account. "
                    "Promote another user to admin before disabling this account."
                )
                return

        reply = QMessageBox.question(
            self,
            f"Confirm {action.capitalize()}",
            f"Are you sure you want to {action} the account "
            f"'{user['username']}' ({user['full_name']})?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self._repo.set_active(user["username"], not is_active)
        self._load_users()