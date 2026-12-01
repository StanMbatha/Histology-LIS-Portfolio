"""
Excel report generator — Lancet Histology LIS.
Phase 6 (integrity fix): two-sheet workbook, print-ready for A4,
all cells locked, both worksheets protected (view and print only).

Sheet 1 — Clinical Record  (A4 landscape, fit to 1 page wide)
Sheet 2 — Audit Trail      (A4 portrait, normal size)

Worksheet protection prevents any editing inside Excel.
The workbook is NOT password-protected for opening — users can
still open, view, and print. They simply cannot modify cell contents.
"""

from datetime import datetime, timezone, timedelta
from typing import Optional

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, Protection
from openpyxl.worksheet.page import PageMargins
from openpyxl.worksheet.protection import SheetProtection

from app.db.connection import get_connection

SAST = timezone(timedelta(hours=2))

# ── Column definitions ────────────────────────────────────────────────────────

CLINICAL_COLS = [
    ("Date",             16),
    ("LP Number",        14),
    ("Specimen Type",    20),
    ("No. of Blocks",    10),
    ("Cassette Colour",  14),
    ("Block Colour",     14),
    ("Tech & Scribe",    14),
    ("VIP Number",       12),
    ("Initial Status",   14),
    ("Grossing Tech",    18),
    ("Embedding Tech",   18),
    ("Microtomy Tech",   18),
]

AUDIT_COLS = [
    ("Date",        16),
    ("LP Number",   14),
    ("Created By",  18),
    ("Created At",  24),
    ("Updated By",  18),
    ("Updated At",  24),
]

# ── Style constants ───────────────────────────────────────────────────────────

_NAVY  = "1B4F8A"
_GREEN = "2E7D4E"
_LIGHT = "EBF2FA"
_WHITE = "FFFFFF"

_THIN   = Side(style="thin", color="000000")
_BORDER = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)

# All cells are locked — this is the default in Excel, but we set it
# explicitly so it takes effect when worksheet protection is enabled.
_LOCKED = Protection(locked=True)

def _hdr_font():   return Font(name="Arial", bold=True, color=_WHITE, size=10)
def _data_font():  return Font(name="Arial", size=10)
def _meta_font():  return Font(name="Arial", bold=True, size=10)
def _title_font(): return Font(name="Arial", bold=True, size=13, color=_NAVY)

_CENTRE = Alignment(horizontal="center", vertical="center", wrap_text=True)
_LEFT   = Alignment(horizontal="left",   vertical="center", wrap_text=False)

# ── Helpers ───────────────────────────────────────────────────────────────────

def _fmt_dt(iso: Optional[str]) -> str:
    if not iso:
        return ""
    return iso.split("+")[0].replace("T", "  ") + "  (SAST)"

def _date_only(iso: Optional[str]) -> str:
    return iso[:10] if iso else ""

def _write_meta(ws, title: str, period: str, staff_label: str,
                exported_by: str, record_count: int, col_count: int) -> int:
    merge_end = chr(ord("A") + col_count - 1)

    ws.merge_cells(f"A1:{merge_end}1")
    ws["A1"] = title
    ws["A1"].font      = _title_font()
    ws["A1"].alignment = _CENTRE
    ws["A1"].protection = _LOCKED

    ws.merge_cells(f"A2:{merge_end}2")
    ws["A2"] = (
        f"Period: {period}    |    Staff: {staff_label}    |    "
        f"Exported by: {exported_by}    |    "
        f"Generated: {datetime.now(SAST).strftime('%Y-%m-%d  %H:%M:%S')} (SAST)"
    )
    ws["A2"].font      = Font(name="Arial", size=9, color="555555")
    ws["A2"].alignment = _CENTRE
    ws["A2"].protection = _LOCKED

    ws.merge_cells(f"A3:{merge_end}3")
    ws["A3"] = f"Total records: {record_count}    |    READ-ONLY REPORT — DO NOT MODIFY"
    ws["A3"].font      = Font(name="Arial", bold=True, size=10, color="AA0000")
    ws["A3"].alignment = Alignment(horizontal="left")
    ws["A3"].protection = _LOCKED

    ws.row_dimensions[1].height = 24
    ws.row_dimensions[2].height = 18
    ws.row_dimensions[3].height = 18
    ws.row_dimensions[4].height = 4
    return 5

def _write_header(ws, row: int, columns: list, colour: str) -> None:
    ws.row_dimensions[row].height = 28
    for col_idx, (name, width) in enumerate(columns, start=1):
        cell = ws.cell(row=row, column=col_idx, value=name.upper())
        cell.font       = _hdr_font()
        cell.fill       = PatternFill("solid", start_color=colour)
        cell.alignment  = _CENTRE
        cell.border     = _BORDER
        cell.protection = _LOCKED
        ws.column_dimensions[cell.column_letter].width = width

def _write_row(ws, row_idx: int, values: list, shade: bool) -> None:
    bg = PatternFill("solid", start_color=_LIGHT if shade else _WHITE)
    ws.row_dimensions[row_idx].height = 16
    for col_idx, value in enumerate(values, start=1):
        cell = ws.cell(row=row_idx, column=col_idx, value=value)
        cell.font       = _data_font()
        cell.fill       = bg
        cell.alignment  = _LEFT
        cell.border     = _BORDER
        cell.protection = _LOCKED

def _protect_sheet(ws, title: str) -> None:
    """
    Lock the worksheet: users can select and copy cells, and print,
    but cannot edit, insert, delete, or format anything.
    No password required to open — protection is against accidental
    or deliberate modification, not against viewing.
    """
    protection = SheetProtection()
    protection.sheet          = True    # enable protection
    protection.selectLockedCells   = False  # allow selecting (for copy/print)
    protection.selectUnlockedCells = False
    protection.insertRows     = True    # block inserting rows
    protection.deleteRows     = True    # block deleting rows
    protection.insertColumns  = True
    protection.deleteColumns  = True
    protection.formatCells    = True    # block formatting
    protection.formatRows     = True
    protection.formatColumns  = True
    protection.sort           = True    # block sorting
    protection.autoFilter     = True    # block filter changes
    ws.protection = protection

def _set_print_landscape_fit(ws) -> None:
    ws.page_setup.paperSize   = ws.PAPERSIZE_A4
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToPage   = True
    ws.page_setup.fitToWidth  = 1
    ws.page_setup.fitToHeight = 0
    ws.page_margins = PageMargins(
        left=0.5, right=0.5, top=0.75, bottom=0.75, header=0.3, footer=0.3
    )
    ws.print_options.horizontalCentered = True

def _set_print_portrait(ws) -> None:
    ws.page_setup.paperSize   = ws.PAPERSIZE_A4
    ws.page_setup.orientation = "portrait"
    ws.page_setup.fitToPage   = False
    ws.page_margins = PageMargins(
        left=0.7, right=0.7, top=0.75, bottom=0.75, header=0.3, footer=0.3
    )
    ws.print_options.horizontalCentered = True

# ── Data queries ──────────────────────────────────────────────────────────────

def _fetch_records(from_dt: datetime, to_dt: datetime,
                   username: Optional[str]) -> list[dict]:
    from_iso = from_dt.isoformat(timespec="seconds")
    to_iso   = to_dt.isoformat(timespec="seconds")
    if username:
        sql    = ("SELECT * FROM histology_records "
                  "WHERE created_at >= ? AND created_at <= ? "
                  "AND (created_by = ? OR updated_by = ?) "
                  "ORDER BY created_at ASC")
        params = (from_iso, to_iso, username, username)
    else:
        sql    = ("SELECT * FROM histology_records "
                  "WHERE created_at >= ? AND created_at <= ? "
                  "ORDER BY created_at ASC")
        params = (from_iso, to_iso)
    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]

def _fetch_all_staff() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT username, full_name FROM users "
            "WHERE is_active = 1 ORDER BY full_name"
        ).fetchall()
    return [dict(r) for r in rows]

# ── Public API ────────────────────────────────────────────────────────────────

def generate_report(
    from_dt: datetime,
    to_dt: datetime,
    username: Optional[str],
    exported_by: str,
    export_label: str,
) -> tuple:
    records = _fetch_records(from_dt, to_dt, username)
    period  = f"{from_dt.strftime('%Y-%m-%d')} to {to_dt.strftime('%Y-%m-%d')}"

    wb = Workbook()

    # ── Sheet 1: Clinical Record ─────────────────────────────────────────────
    ws1 = wb.active
    ws1.title = "Clinical Record"

    hdr_row = _write_meta(
        ws1, "LANCET HISTOLOGY LIS — CLINICAL RECORD",
        period, export_label, exported_by, len(records), len(CLINICAL_COLS)
    )
    _write_header(ws1, hdr_row, CLINICAL_COLS, _NAVY)
    ws1.freeze_panes = f"A{hdr_row + 1}"

    for i, r in enumerate(records):
        _write_row(ws1, hdr_row + 1 + i, [
            _date_only(r.get("created_at")),
            r.get("lp_number", ""),
            r.get("specimen_type", ""),
            r.get("number_of_blocks", ""),
            r.get("cassette_colour", ""),
            r.get("block_colour", ""),
            r.get("tech_scribe_initials", ""),
            r.get("vip_number", ""),
            r.get("initial_status", ""),
            r.get("grossing_technician", ""),
            r.get("embedding_technician", ""),
            r.get("microtomy_technician", ""),
        ], shade=(i % 2 == 0))

    _set_print_landscape_fit(ws1)
    _protect_sheet(ws1, "Clinical Record")   # ← lock sheet

    # ── Sheet 2: Audit Trail ─────────────────────────────────────────────────
    ws2 = wb.create_sheet("Audit Trail")

    hdr_row2 = _write_meta(
        ws2, "LANCET HISTOLOGY LIS — AUDIT TRAIL",
        period, export_label, exported_by, len(records), len(AUDIT_COLS)
    )
    _write_header(ws2, hdr_row2, AUDIT_COLS, _GREEN)
    ws2.freeze_panes = f"A{hdr_row2 + 1}"

    for i, r in enumerate(records):
        _write_row(ws2, hdr_row2 + 1 + i, [
            _date_only(r.get("created_at")),
            r.get("lp_number", ""),
            r.get("created_by", ""),
            _fmt_dt(r.get("created_at")),
            r.get("updated_by", "") or "",
            _fmt_dt(r.get("updated_at")),
        ], shade=(i % 2 == 0))

    _set_print_portrait(ws2)
    _protect_sheet(ws2, "Audit Trail")       # ← lock sheet

    wb.active = ws1
    return wb, len(records)