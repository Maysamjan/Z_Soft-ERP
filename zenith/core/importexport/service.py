"""Import service for products, customers and suppliers (CSV).

Supports: template download (column headers), row validation, duplicate
detection, an error preview and both **partial** (skip bad rows) and **full**
(all-or-nothing) rollback modes. Because the whole import runs inside one unit
of work, full-rollback mode leaves the database untouched on any error.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from zenith.core.authorization import Permissions
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.database.base import money
from zenith.core.errors import ValidationError
from zenith.core.models.catalog import Item
from zenith.core.models.parties import Party, PartyRole
from zenith.modules.catalog import CatalogService
from zenith.modules.parties import PartyService

TEMPLATES: dict[str, list[str]] = {
    "products": ["name", "sku", "barcode", "cost_price", "sale_price", "wholesale_price"],
    "customers": ["name", "phone", "email", "opening_balance"],
    "suppliers": ["name", "phone", "email", "opening_balance"],
}


@dataclass
class ImportSummary:
    kind: str
    total: int = 0
    created: int = 0
    skipped: int = 0
    errors: list[tuple[int, str]] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


class ImportService:
    def __init__(self) -> None:
        self._catalog = CatalogService()
        self._parties = PartyService()

    # -- templates -------------------------------------------------------
    def template_columns(self, kind: str) -> list[str]:
        if kind not in TEMPLATES:
            raise ValidationError(f"Unknown import type '{kind}'.")
        return list(TEMPLATES[kind])

    def write_template(self, kind: str, path: str | Path) -> Path:
        path = Path(path)
        with path.open("w", newline="", encoding="utf-8-sig") as handle:
            csv.writer(handle).writerow(self.template_columns(kind))
        return path

    def read_csv(self, path: str | Path) -> list[dict]:
        with Path(path).open(newline="", encoding="utf-8-sig") as handle:
            return list(csv.DictReader(handle))

    # -- import ----------------------------------------------------------
    def import_rows(
        self,
        session: Session,
        ctx: SecurityContext,
        kind: str,
        rows: list[dict],
        *,
        mode: str = "full",  # "full" = all-or-nothing, "partial" = skip bad rows
    ) -> ImportSummary:
        ctx.require(Permissions.CREATE)
        if kind not in TEMPLATES:
            raise ValidationError(f"Unknown import type '{kind}'.")

        summary = ImportSummary(kind=kind, total=len(rows))
        importer = {
            "products": self._import_product,
            "customers": lambda s, c, r: self._import_party(s, c, r, "CUSTOMER"),
            "suppliers": lambda s, c, r: self._import_party(s, c, r, "SUPPLIER"),
        }[kind]

        for index, row in enumerate(rows, start=2):  # row 1 is the header
            try:
                created = importer(session, ctx, row)
                if created:
                    summary.created += 1
                else:
                    summary.skipped += 1
            except (ValidationError, InvalidOperation, ValueError) as exc:
                summary.errors.append((index, str(exc)))
                if mode == "full":
                    # Abort so the surrounding unit of work rolls everything back.
                    raise ValidationError(
                        f"Import aborted at row {index}: {exc} "
                        f"({summary.created} would-be rows rolled back)."
                    ) from exc

        return summary

    # -- row handlers ----------------------------------------------------
    def _dec(self, value, default="0") -> Decimal:
        text = (value or "").strip() or default
        return money(Decimal(text))

    def _import_product(self, session, ctx, row) -> bool:
        name = (row.get("name") or "").strip()
        if not name:
            raise ValidationError("Missing product name.")
        sku = (row.get("sku") or "").strip() or None
        barcode = (row.get("barcode") or "").strip() or None
        # Duplicate detection by sku/barcode.
        if sku and session.execute(select(Item.id).where(Item.sku == sku)).first():
            return False
        if barcode and session.execute(select(Item.id).where(Item.barcode == barcode)).first():
            return False
        self._catalog.create_item(
            session, ctx, name=name, sku=sku, barcode=barcode,
            cost_price=self._dec(row.get("cost_price")),
            sale_price=self._dec(row.get("sale_price")),
            wholesale_price=self._dec(row.get("wholesale_price")),
        )
        return True

    def _import_party(self, session, ctx, row, role) -> bool:
        name = (row.get("name") or "").strip()
        if not name:
            raise ValidationError("Missing party name.")
        phone = (row.get("phone") or "").strip() or None
        # Duplicate detection by name + phone within the same role.
        existing = session.execute(
            select(Party).where(Party.name == name)
        ).scalars().all()
        for party in existing:
            same_phone = (party.phone or "") == (phone or "")
            has_role = any(r.role_code == role for r in party.roles)
            if same_phone and has_role:
                return False
        self._parties.create(
            session, ctx, name=name, roles=[role], phone=phone,
            email=(row.get("email") or "").strip() or None,
            opening_balance=self._dec(row.get("opening_balance")),
        )
        return True
