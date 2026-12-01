"""
Audit Trail Viewer — Lancet Histology LIS.
Phase 5: per-LP full history (all staff) + Department Activity Feed (admin).

The Activity Feed is deliberately NOT a full history dump — one row per
LP showing only its latest action and current saved state. Admins can
double-click any row to drill into that LP's full history in-place.
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QDialog, QHBoxLayout, QHeaderView, QLabel, QPushButton,
    QSizePolicy, QTabWidget, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

from app import session
from app.db.repositories.audit_repo import AuditRepository

# ── Stylesheet ────────────────────────────────────────────────────────────────

DIALOG_STYLE = """
    QDialog, QWidget {
        background-color: #F0F2F5;
        font-family: 'Segoe UI', Arial, sans-serif;
        font-size: 13px;
        font-weight: 600;
        color: #0A0A0A;
    }
    QTabWidget::pane {
        border: 2px solid #000000;
        border-top: none;
        background-color: #FFFFFF;
    }
    QTabBar::tab {
        background-color: #D0D5DC;
        color: #0A0A0A;
        font-weight: 800;
        font-size: 12px;
        letter-spacing: 0.5px;
        padding: 8px 24px;
        border: 2px solid #000000;
        border-bottom: none;
        margin-right: 2px;
    }
    QTabBar::tab:selected {
        background-color: #1B4F8A;
        color: #FFFFFF;
    }
    QTabBar::tab:hover:!selected {
        background-color: #B0B8C4;
    }
    QTableWidget {
        background-color: #FFFFFF;
        border: none;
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
"""

CLOSE_BTN_STYLE = """
    QPushButton {
        background-color: #1B4F8A;
        color: #FFFFFF;
        border: 2px solid #000000;
        border-radius: 0px;
        padding: 10px 36px;
        font-weight: 800;
        font-size: 13px;
        letter-spacing: 0.5px;
    }
    QPushButton:hover   { background-color: #154078; }
    QPushButton:pressed { background-color: #0F3060; }
"""

BACK_BTN_STYLE = """
    QPushButton {
        background-color: #3A3A3A;
        color: #FFFFFF;
        border: 2px solid #000000;
        border-radius: 0px;
        padding: 8px 24px;
        font-weight: 800;
        font-size: 12px;
        letter-spacing: 0.5px;
    }
    QPushButton:hover   { background-color: #222222; }
    QPushButton:pressed { background-color: #000000; }
"""

# ── Column definitions ────────────────────────────────────────────────────────

LP_COLS   = ["Action", "Changed By", "Date & Time (SAST)", "Field", "Old Value", "New Value"]
FEED_COLS = [
    "LP Number", "Specimen Type", "Status", "Cassette Colour", "Block Colour",
    "Blocks", "Grossing Tech", "Embedding Tech", "Microtomy Tech",
    "Last Action", "Last Changed By", "Last Changed At (SAST)",
]

# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_table(columns: list) -> QTableWidget:
    t = QTableWidget()
    t.setColumnCount(len(columns))
    t.setHorizontalHeaderLabels(columns)
    t.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    t.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    t.setAlternatingRowColors(False)
    t.verticalHeader().setVisible(False)
    t.setShowGrid(True)
    t.setSortingEnabled(True)
    return t


def _cell(text: str, centre: bool = False) -> QTableWidgetItem:
    item = QTableWidgetItem(str(text) if text else "—")
    if centre:
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
    return item


def _fmt_ts(iso: str) -> str:
    """2026-06-19T22:46:17+02:00  →  2026-06-19  22:46:17  (SAST)"""
    if not iso:
        return "—"
    dt_part = iso.split("+")[0]
    dt_part = dt_part.replace("T", "  ")
    return f"{dt_part}  (SAST)"


def _fill_lp_table(table: QTableWidget, rows: list) -> int:
    """Full per-LP history — every CREATE/UPDATE row, unchanged from before."""
    table.setRowCount(len(rows))
    green = QColor("#E6F4EC")
    for r_idx, row in enumerate(rows):
        is_create = row["action"] == "CREATE"
        cells = [
            _cell(row["action"], centre=True),
            _cell(row["changed_by"]),
            _cell(_fmt_ts(row["changed_at"])),
            _cell("—" if is_create else (row.get("field_name") or "—")),
            _cell("—" if is_create else (row.get("old_value")  or "—")),
            _cell("—" if is_create else (row.get("new_value")  or "—")),
        ]
        for c_idx, item in enumerate(cells):
            if is_create:
                item.setBackground(green)
            table.setItem(r_idx, c_idx, item)
    return len(rows)


def _fill_feed_table(table: QTableWidget, rows: list) -> int:
    """
    Department Activity Feed — ONE row per LP, latest action + current
    snapshot. Each row's LP number is stashed in Qt.ItemDataRole.UserRole
    on the first cell so double-click can read it back without re-parsing
    displayed text.
    """
    table.setRowCount(len(rows))
    create_colour = QColor("#E6F4EC")
    update_colour = QColor("#FFFFFF")
    for r_idx, row in enumerate(rows):
        is_create = row["last_action"] == "CREATE"
        lp_item = _cell(row["lp_number"])
        lp_item.setData(Qt.ItemDataRole.UserRole, row["lp_number"])

        cells = [
            lp_item,
            _cell(row.get("specimen_type") or "—"),
            _cell(row.get("initial_status") or "—"),
            _cell(row.get("cassette_colour") or "—"),
            _cell(row.get("block_colour") or "—"),
            _cell(row.get("number_of_blocks"), centre=True),
            _cell(row.get("grossing_technician") or "—"),
            _cell(row.get("embedding_technician") or "—"),
            _cell(row.get("microtomy_technician") or "—"),
            _cell(row["last_action"], centre=True),
            _cell(row["last_changed_by"]),
            _cell(_fmt_ts(row["last_changed_at"])),
        ]
        bg = create_colour if is_create else update_colour
        for c_idx, item in enumerate(cells):
            item.setBackground(bg)
            table.setItem(r_idx, c_idx, item)
    return len(rows)


# ── Dialog ────────────────────────────────────────────────────────────────────

class AuditTrailDialog(QDialog):
    """
    Opens on the LP History tab for `lp_number`. Admins additionally get
    a Department Activity Feed tab — one row per LP, latest action only.
    Double-clicking a feed row re-targets the LP History tab to that LP
    and switches to it, so drilling into a case never opens a second
    window on top of this one.
    """

    def __init__(self, lp_number: str, parent=None) -> None:
        super().__init__(parent)
        self._lp_number = lp_number
        self._repo = AuditRepository()
        self._is_admin = session.is_admin()

        self.setWindowTitle("Audit Trail — Lancet Histology LIS")
        self.setMinimumSize(1040, 720)
        self.resize(1080, 740)
        self.setModal(True)

        self._build_ui()
        self.setStyleSheet(DIALOG_STYLE)
        self._load_lp_tab()
        if self._is_admin:
            self._load_feed_tab()

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_title_bar())
        root.addWidget(self._build_tabs(), stretch=1)
        root.addWidget(self._build_button_bar())

    def _build_title_bar(self) -> QWidget:
        w = QWidget()
        w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        w.setStyleSheet(
            "background-color: #1B4F8A; border-bottom: 3px solid #000000;"
        )
        w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        h = QHBoxLayout(w)
        h.setContentsMargins(20, 14, 20, 14)
        h.setSpacing(0)

        self._title_label = QLabel("AUDIT TRAIL")
        self._title_label.setStyleSheet(
            "color: #FFFFFF; font-size: 16px; font-weight: 800; "
            "letter-spacing: 1px; background-color: transparent; "
            "text-decoration: none; border: none;"
        )

        current_user = session.get_current_user()
        self._sub_label = QLabel()
        self._sub_label.setStyleSheet(
            "color: #D0E8FF; font-size: 12px; font-weight: 700; "
            "background-color: transparent; text-decoration: none; border: none;"
        )
        self._update_subtitle()

        left = QVBoxLayout()
        left.setSpacing(4)
        left.addWidget(self._title_label)
        left.addWidget(self._sub_label)

        h.addLayout(left)
        h.addStretch()
        return w

    def _update_subtitle(self) -> None:
        current_user = session.get_current_user()
        self._sub_label.setText(
            f"LP Number: {self._lp_number}    |    "
            f"Viewed by: {current_user.full_name}  "
            f"({current_user.role.upper()})"
        )

    def _build_tabs(self) -> QTabWidget:
        self._tabs = QTabWidget()

        self._tab_lp = self._build_lp_tab()
        self._tabs.addTab(self._tab_lp, "  LP HISTORY  ")

        if self._is_admin:
            self._tab_feed = self._build_feed_tab()
            self._tabs.addTab(self._tab_feed, "  DEPARTMENT ACTIVITY FEED  ")

        return self._tabs

    def _build_lp_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        self._lp_summary = QLabel()
        self._lp_summary.setStyleSheet(
            "background-color: #FFFFFF; color: #1B4F8A; font-weight: 700; "
            "font-size: 12px; padding: 6px 12px; border-bottom: 2px solid #000000;"
        )
        v.addWidget(self._lp_summary)

        self._lp_table = _make_table(LP_COLS)
        v.addWidget(self._lp_table, stretch=1)
        return w

    def _build_feed_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        self._feed_summary = QLabel()
        self._feed_summary.setStyleSheet(
            "background-color: #FFFFFF; color: #1B4F8A; font-weight: 700; "
            "font-size: 12px; padding: 6px 12px; border-bottom: 2px solid #000000;"
        )
        v.addWidget(self._feed_summary)

        hint = QLabel("  Double-click a row to view that case's full history  ")
        hint.setStyleSheet(
            "background-color: #FFF4D6; color: #6A4A00; font-weight: 700; "
            "font-size: 11px; padding: 4px 12px; border-bottom: 1px solid #000000;"
        )
        v.addWidget(hint)

        self._feed_table = _make_table(FEED_COLS)
        self._feed_table.cellDoubleClicked.connect(self._on_feed_row_double_clicked)
        v.addWidget(self._feed_table, stretch=1)
        return w

    def _build_button_bar(self) -> QWidget:
        w = QWidget()
        w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        w.setStyleSheet(
            "background-color: #E0E4EA; border-top: 2px solid #000000;"
        )
        w.setFixedHeight(64)

        h = QHBoxLayout(w)
        h.setContentsMargins(16, 12, 16, 12)

        close_btn = QPushButton("CLOSE")
        close_btn.setStyleSheet(CLOSE_BTN_STYLE)
        close_btn.setFixedHeight(40)
        close_btn.setMinimumWidth(130)
        close_btn.clicked.connect(self.reject)

        h.addStretch()
        h.addWidget(close_btn)
        return w

    # ── Load data ─────────────────────────────────────────────────────────────

    def _load_lp_tab(self) -> None:
        lp_rows = self._repo.get_by_lp(self._lp_number)
        count = _fill_lp_table(self._lp_table, lp_rows)
        self._lp_summary.setText(
            f"  {count} audit entr{'y' if count == 1 else 'ies'} for LP {self._lp_number}"
        )
        self._lp_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self._lp_table.horizontalHeader().setStretchLastSection(True)

    def _load_feed_tab(self) -> None:
        feed_rows = self._repo.get_department_activity_feed()
        count = _fill_feed_table(self._feed_table, feed_rows)
        self._feed_summary.setText(
            f"  {count} case{'s' if count != 1 else ''} with recorded activity "
            f"— showing latest action per LP, not full history"
        )
        self._feed_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self._feed_table.horizontalHeader().setStretchLastSection(True)

    # ── Behaviour ────────────────────────────────────────────────────────────

    def _on_feed_row_double_clicked(self, row: int, _column: int) -> None:
        lp_item = self._feed_table.item(row, 0)
        if lp_item is None:
            return
        target_lp = lp_item.data(Qt.ItemDataRole.UserRole)
        if not target_lp:
            return

        # Re-target this same dialog to the selected LP and switch to
        # the LP History tab — no second dialog opened on top.
        self._lp_number = target_lp
        self._update_subtitle()
        self._load_lp_tab()
        self._tabs.setCurrentWidget(self._tab_lp)