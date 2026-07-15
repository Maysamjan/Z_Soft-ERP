"""Export a :class:`ReportResult` to CSV, Excel or PDF.

CSV uses the standard library. Excel uses openpyxl. PDF uses reportlab. Excel
and PDF are imported lazily so a headless/minimal install can still export CSV.
"""

from __future__ import annotations

import csv
from pathlib import Path

from zenith.core.errors import ValidationError
from zenith.core.reporting.models import ReportResult


def export_report(result: ReportResult, path: str | Path, fmt: str | None = None) -> Path:
    path = Path(path)
    fmt = (fmt or path.suffix.lstrip(".")).lower()
    if fmt == "csv":
        return _to_csv(result, path)
    if fmt in ("xlsx", "excel"):
        return _to_excel(result, path)
    if fmt == "pdf":
        return _to_pdf(result, path)
    raise ValidationError(f"Unsupported export format '{fmt}'.")


def _to_csv(result: ReportResult, path: Path) -> Path:
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(result.columns)
        for row in result.rows:
            writer.writerow([_cell(c) for c in row])
        if result.totals:
            writer.writerow([])
            for key, value in result.totals.items():
                writer.writerow([key, _cell(value)])
    return path


def _to_excel(result: ReportResult, path: Path) -> Path:
    from openpyxl import Workbook
    from openpyxl.styles import Font

    wb = Workbook()
    ws = wb.active
    ws.title = result.code[:31]
    ws.append([result.title])
    ws["A1"].font = Font(bold=True, size=14)
    ws.append(result.columns)
    for cell in ws[2]:
        cell.font = Font(bold=True)
    for row in result.rows:
        ws.append([_cell(c) for c in row])
    if result.totals:
        ws.append([])
        for key, value in result.totals.items():
            ws.append([key, _cell(value)])
    wb.save(path)
    return path


def _to_pdf(result: ReportResult, path: Path) -> Path:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(path), pagesize=A4)
    elements = [Paragraph(result.title, styles["Title"]), Spacer(1, 12)]
    data = [result.columns] + [[str(_cell(c)) for c in row] for row in result.rows]
    if result.totals:
        for key, value in result.totals.items():
            data.append([key] + [""] * (len(result.columns) - 2) + [str(_cell(value))])
    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    return path


def _cell(value: object) -> object:
    if value is None:
        return ""
    return value
