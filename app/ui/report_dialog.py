"""
Export Report dialog — Lancet Histology LIS.
Phase 6: date range picker, optional staff filter (admin only),
         Save As dialog, optional auto-open.
"""

import os
import subprocess
import sys
from datetime import datetime, timezone, timedelta, date

from PySide6.QtCore import Qt, QDate
from PySide6.QtWidgets import (
    QComboBox, QDateEdit, QDialog, QFormLayout, QHBoxLayout,
    QLabel, QMessageBox, QPushButton, QSizePolicy,
    QVBoxLayout, QWidget,
    QFileDialog,
)

from app import session
from app.reporting.report_generator import generate_report, _fetch_all_staff

SAST = timezone(timedelta(hours=2))

DIALOG_STYLE = """
    QDialog, QWidget {
        background-color: #F0F2F5;
        font-family: 'Segoe UI', Arial, sans-serif;
        font-size: 13px;
        font-weight: 600;
        color: #0A0A0A;
    }
    QDateEdit, QComboBox {
        background-color: #FFFFFF;
        border: 2px solid #000000;
        border-radius: 0px;
        padding: 6px 10px;
        font-size: 13px;
        font-weight: 700;
        min-height: 32px;
    }
    QDateEdit:focus, QComboBox:focus {
        border: 2px solid #1B4F8A;
    }
    QComboBox::drop-down {
        border-left: 1px solid #000000;
        width: 24px;
    }
    QLabel#section_label {
        font-weight: 800;
        font-size: 11px;
        letter-spacing: 0.5px;
        color: #555555;
        text-transform: uppercase;
        padding-top: 8px;
    }
    QLabel#info_label {
        color: #1B4F8A;
        font-size: 11px;
        font-weight: 700;
        padding: 6px 10px;
        background-color: #EBF2FA;
        border: 1px solid #9BBCD8;
    }
"""

GENERATE_BTN_STYLE = """
    QPushButton {
        background-color: #2E7D4E;
        color: #FFFFFF;
        border: 2px solid #000000;
        border-radius: 0px;
        padding: 10px 36px;
        font-weight: 800;
        font-size: 14px;
        letter-spacing: 0.5px;
    }
    QPushButton:hover   { background-color: #236040; }
    QPushButton:pressed { background-color: #1A4A30; }
    QPushButton:disabled {
        background-color: #B0B0B0;
        color: #E8E8E8;
        border: 2px solid #888888;
    }
"""

CANCEL_BTN_STYLE = """
    QPushButton {
        background-color: #3A3A3A;
        color: #FFFFFF;
        border: 2px solid #000000;
        border-radius: 0px;
        padding: 10px 24px;
        font-weight: 800;
        font-size: 13px;
    }
    QPushButton:hover   { background-color: #222222; }
    QPushButton:pressed { background-color: #000000; }
"""


def _open_file(path: str) -> None:
    """Cross-platform file open — works on Windows, macOS, Linux."""
    if sys.platform == "win32":
        os.startfile(path)
    elif sys.platform == "darwin":
        subprocess.call(["open", path])
    else:
        subprocess.call(["xdg-open", path])


class ReportDialog(QDialog):

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._user = session.get_current_user()
        self._is_admin = session.is_admin()
        self._staff_list = _fetch_all_staff() if self._is_admin else []

        self.setWindowTitle("Export Report — Lancet Histology LIS")
        self.setFixedWidth(480)
        self.setModal(True)

        self._build_ui()
        self.setStyleSheet(DIALOG_STYLE)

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
        v.setContentsMargins(28, 20, 28, 20)
        v.setSpacing(10)

        # ── Date range ───────────────────────────────────────────────────────
        date_lbl = QLabel("DATE RANGE")
        date_lbl.setObjectName("section_label")
        v.addWidget(date_lbl)

        form = QFormLayout()
        form.setVerticalSpacing(8)
        form.setHorizontalSpacing(16)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        today = QDate.currentDate()
        first_of_month = QDate(today.year(), today.month(), 1)

        self._from_date = QDateEdit()
        self._from_date.setCalendarPopup(True)
        self._from_date.setDate(first_of_month)
        self._from_date.setDisplayFormat("yyyy-MM-dd")

        self._to_date = QDateEdit()
        self._to_date.setCalendarPopup(True)
        self._to_date.setDate(today)
        self._to_date.setDisplayFormat("yyyy-MM-dd")

        form.addRow("From:", self._from_date)
        form.addRow("To:",   self._to_date)
        v.addLayout(form)

        # ── Staff filter (admin only) ─────────────────────────────────────────
        if self._is_admin:
            staff_lbl = QLabel("STAFF FILTER")
            staff_lbl.setObjectName("section_label")
            v.addWidget(staff_lbl)

            self._staff_combo = QComboBox()
            self._staff_combo.addItem("All Staff", userData=None)
            for s in self._staff_list:
                self._staff_combo.addItem(s["full_name"], userData=s["username"])
            v.addWidget(self._staff_combo)
        else:
            # Staff see a note explaining their export is scoped to their own work
            info = QLabel(f"Export will include your work only ({self._user.full_name}).")
            info.setObjectName("info_label")
            info.setWordWrap(True)
            v.addWidget(info)

        v.addSpacing(12)

        # ── Buttons ──────────────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        cancel_btn = QPushButton("CANCEL")
        cancel_btn.setStyleSheet(CANCEL_BTN_STYLE)
        cancel_btn.setFixedHeight(42)
        cancel_btn.clicked.connect(self.reject)

        self._generate_btn = QPushButton("GENERATE REPORT")
        self._generate_btn.setStyleSheet(GENERATE_BTN_STYLE)
        self._generate_btn.setFixedHeight(42)
        self._generate_btn.clicked.connect(self._do_generate)

        btn_row.addWidget(cancel_btn)
        btn_row.addSpacing(8)
        btn_row.addWidget(self._generate_btn)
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
        v.setContentsMargins(20, 10, 20, 10)
        v.setSpacing(2)

        title = QLabel("EXPORT REPORT")
        title.setStyleSheet(
            "color: #FFFFFF; font-size: 16px; font-weight: 800; "
            "letter-spacing: 1px; background-color: transparent; border: none;"
        )

        sub_text = (
            "Full department export" if self._is_admin
            else f"My activity — {self._user.full_name}"
        )
        sub = QLabel(sub_text)
        sub.setStyleSheet(
            "color: #D0E8FF; font-size: 11px; font-weight: 700; "
            "background-color: transparent; border: none;"
        )

        v.addWidget(title)
        v.addWidget(sub)
        return w

    # ── Logic ─────────────────────────────────────────────────────────────────

    def _do_generate(self) -> None:
        # Validate date range
        from_qdate = self._from_date.date()
        to_qdate   = self._to_date.date()

        if from_qdate > to_qdate:
            QMessageBox.warning(
                self, "Invalid Date Range",
                "The 'From' date must be before or equal to the 'To' date."
            )
            return

        # Build datetime bounds (SAST, inclusive of full 'to' day)
        from_dt = datetime(
            from_qdate.year(), from_qdate.month(), from_qdate.day(),
            0, 0, 0, tzinfo=SAST
        )
        to_dt = datetime(
            to_qdate.year(), to_qdate.month(), to_qdate.day(),
            23, 59, 59, tzinfo=SAST
        )

        # Determine username filter and label
        if self._is_admin:
            selected_username = self._staff_combo.currentData()   # None = all staff
            selected_label    = self._staff_combo.currentText()
        else:
            selected_username = self._user.username
            selected_label    = self._user.full_name

        # Ask user where to save
        default_name = (
            f"Lancet_Histology_Report_"
            f"{from_qdate.toString('yyyyMMdd')}_to_"
            f"{to_qdate.toString('yyyyMMdd')}.xlsx"
        )
        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Report As",
            default_name,
            "Excel Files (*.xlsx)",
        )
        if not save_path:
            return   # user cancelled the Save As dialog

        if not save_path.endswith(".xlsx"):
            save_path += ".xlsx"

        # Generate
        self._generate_btn.setEnabled(False)
        self._generate_btn.setText("GENERATING…")

        try:
            wb, record_count = generate_report(
                from_dt=from_dt,
                to_dt=to_dt,
                username=selected_username,
                exported_by=self._user.full_name,
                export_label=selected_label,
            )
            wb.save(save_path)
        except Exception as exc:
            QMessageBox.critical(self, "Export Failed", str(exc))
            self._generate_btn.setEnabled(True)
            self._generate_btn.setText("GENERATE REPORT")
            return

        self._generate_btn.setEnabled(True)
        self._generate_btn.setText("GENERATE REPORT")

        # Success — show record count and offer to open the file
        reply = QMessageBox.information(
            self,
            "Report Generated",
            f"{record_count} record{'s' if record_count != 1 else ''} exported "
            f"to:\n{save_path}\n\nWould you like to open the file now?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                _open_file(save_path)
            except Exception:
                pass   # silently ignore if no app is associated with xlsx

        self.accept()