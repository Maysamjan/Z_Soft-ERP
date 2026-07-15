"""Print service: render a document to HTML (configurable) or PDF.

HTML is produced from the stored/`default` template so customers can customise
it without code. PDF is produced with reportlab from the same data, for a
pixel-stable A4/receipt output and headless export. A QR code is embedded when
the optional ``qrcode`` package is available; otherwise the document number is
shown as text.
"""

from __future__ import annotations

import base64
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from zenith.core.authorization import Permissions
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.database.base import money
from zenith.core.errors import NotFoundError
from zenith.core.models.audit import PrintTemplate
from zenith.core.models.catalog import Item
from zenith.core.models.documents import Document, DocumentType
from zenith.core.models.organization import Business
from zenith.core.models.parties import Party
from zenith.core.printing.templates import base_css, default_body


def _fmt(value: Decimal | int | str | None) -> str:
    if value is None:
        return "0.00"
    return f"{money(value):,.2f}"


class PrintService:
    def build_context(self, session: Session, document_id: int) -> dict:
        doc = session.get(Document, document_id)
        if doc is None:
            raise NotFoundError(f"Document {document_id} not found.")
        business = session.execute(select(Business)).scalars().first()
        party = session.get(Party, doc.party_id) if doc.party_id else None
        doc_type = session.execute(
            select(DocumentType).where(DocumentType.code == doc.doc_type_code)
        ).scalars().first()
        lines = []
        for idx, line in enumerate(doc.lines, start=1):
            item = session.get(Item, line.item_id) if line.item_id else None
            lines.append(
                {
                    "index": idx,
                    "name": item.name if item else (line.description or ""),
                    "quantity": _fmt(line.quantity),
                    "unit_price": _fmt(line.unit_price),
                    "discount": _fmt(line.discount),
                    "total": _fmt(line.line_total),
                }
            )
        return {
            "doc": doc,
            "doc_type": doc_type,
            "business": business,
            "party": party,
            "lines": lines,
        }

    # -- HTML ------------------------------------------------------------
    def render_html(
        self, session: Session, ctx: SecurityContext, document_id: int,
        template_code: str = "invoice_a4", language: str = "fa",
    ) -> str:
        ctx.require(Permissions.PRINT)
        data = self.build_context(session, document_id)
        template = session.execute(
            select(PrintTemplate).where(PrintTemplate.code == template_code)
        ).scalars().first()
        body = template.body if (template and template.body) else default_body(template_code)

        doc = data["doc"]
        business = data["business"]
        line_html = "".join(
            f"<tr><td>{l['index']}</td><td>{l['name']}</td><td>{l['quantity']}</td>"
            f"<td>{l['unit_price']}</td><td>{l['discount']}</td><td>{l['total']}</td></tr>"
            for l in data["lines"]
        )
        replacements = {
            "css": base_css(),
            "dir": "rtl" if language in ("fa", "ps", "ar") else "ltr",
            "business_name": business.name if business else "",
            "business_address": business.address if business and business.address else "",
            "business_phone": business.phone if business and business.phone else "",
            "doc_title": data["doc_type"].name if data["doc_type"] else doc.doc_type_code,
            "number": doc.number or "",
            "doc_date": doc.doc_date.isoformat(),
            "party_name": data["party"].name if data["party"] else "-",
            "currency": doc.currency,
            "subtotal": _fmt(doc.subtotal),
            "discount_total": _fmt(doc.discount_total),
            "tax_total": _fmt(doc.tax_total),
            "grand_total": _fmt(doc.grand_total),
            "paid_total": _fmt(doc.paid_total),
            "notes": doc.notes or "",
            "footer": "",
            "qr": self._qr_html(doc.number or ""),
            "LINES": line_html,
        }
        rendered = body
        for key, value in replacements.items():
            rendered = rendered.replace("{{" + key + "}}", str(value))
        return rendered

    def save_html(
        self, session: Session, ctx: SecurityContext, document_id: int,
        path: str | Path, **kwargs,
    ) -> Path:
        html = self.render_html(session, ctx, document_id, **kwargs)
        path = Path(path)
        path.write_text(html, encoding="utf-8")
        return path

    def _qr_html(self, payload: str) -> str:
        try:
            import qrcode  # type: ignore
            import io

            img = qrcode.make(payload)
            buffer = io.BytesIO()
            img.save(buffer, format="PNG")
            b64 = base64.b64encode(buffer.getvalue()).decode()
            return f'<img src="data:image/png;base64,{b64}" width="80" height="80">'
        except Exception:
            return f"<span>[{payload}]</span>"

    # -- PDF -------------------------------------------------------------
    def render_pdf(
        self, session: Session, ctx: SecurityContext, document_id: int,
        path: str | Path, template_code: str = "invoice_a4",
    ) -> Path:
        ctx.require(Permissions.PRINT)
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import (
            Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
        )

        data = self.build_context(session, document_id)
        doc = data["doc"]
        business = data["business"]
        styles = getSampleStyleSheet()
        path = Path(path)
        pdf = SimpleDocTemplate(str(path), pagesize=A4)
        elements = [
            Paragraph(business.name if business else "Invoice", styles["Title"]),
            Paragraph(
                f"{data['doc_type'].name if data['doc_type'] else doc.doc_type_code} "
                f"No: {doc.number} — {doc.doc_date.isoformat()}",
                styles["Normal"],
            ),
            Paragraph(f"Party: {data['party'].name if data['party'] else '-'}", styles["Normal"]),
            Spacer(1, 10),
        ]
        table_data = [["#", "Item", "Qty", "Price", "Disc", "Total"]]
        for l in data["lines"]:
            table_data.append([l["index"], l["name"], l["quantity"], l["unit_price"],
                               l["discount"], l["total"]])
        table_data.append(["", "", "", "", "Total", _fmt(doc.grand_total)])
        table = Table(table_data, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                ]
            )
        )
        elements.append(table)
        pdf.build(elements)
        return path
