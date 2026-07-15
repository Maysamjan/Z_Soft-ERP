"""The universal document/transaction engine.

All commercial transactions flow through here. Posting behaviour is read from
``document_types`` (data-driven), so adding a new document type never requires
an ``if/elif`` chain. Approval posts inventory movements atomically; approved
financial documents can never be hard-deleted, only cancelled with a reversing
movement.

This is the layer that guarantees:

* atomic sales / purchases / returns (one unit of work);
* inventory decreases on sale approval and increases on purchase approval;
* permission checks in the service layer (not just the UI).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from zenith.app.constants import DocumentStatusCode
from zenith.core.audit import AuditService
from zenith.core.authorization import Permissions
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.database.base import money
from zenith.core.errors import DomainRuleError, NotFoundError, ValidationError
from zenith.core.models.catalog import Item
from zenith.core.models.documents import Document, DocumentLine, DocumentType
from zenith.modules.common import next_number
from zenith.modules.inventory.service import InventoryService


@dataclass
class LineInput:
    item_id: int | None = None
    description: str | None = None
    quantity: Decimal | int | str = 1
    unit_price: Decimal | int | str = 0
    discount: Decimal | int | str = 0
    tax: Decimal | int | str = 0
    unit_cost: Decimal | int | str = 0
    variant_id: int | None = None
    batch_number: str | None = None
    expiry_date: date | None = None
    serial_number: str | None = None
    extra_data: str | None = None

    def line_total(self) -> Decimal:
        return money(
            money(self.quantity) * money(self.unit_price)
            - money(self.discount)
            + money(self.tax)
        )


class DocumentService:
    def __init__(
        self,
        inventory: InventoryService | None = None,
        audit: AuditService | None = None,
    ) -> None:
        self._inventory = inventory or InventoryService()
        self._audit = audit or AuditService()

    # -- helpers ---------------------------------------------------------
    def _doc_type(self, session: Session, code: str) -> DocumentType:
        dt = (
            session.query(DocumentType)
            .filter(DocumentType.code == code)
            .one_or_none()
        )
        if dt is None:
            raise NotFoundError(f"Unknown document type '{code}'.")
        return dt

    # -- creation --------------------------------------------------------
    def create_document(
        self,
        session: Session,
        ctx: SecurityContext,
        *,
        doc_type_code: str,
        lines: list[LineInput],
        party_id: int | None = None,
        warehouse_id: int | None = None,
        doc_date: date | None = None,
        currency: str = "AFN",
        notes: str | None = None,
        extra_data: str | None = None,
    ) -> Document:
        ctx.require(Permissions.CREATE)
        doc_type = self._doc_type(session, doc_type_code)
        if not lines:
            raise ValidationError("A document must have at least one line.")

        has_discount = any(money(l.discount) > 0 for l in lines)
        if has_discount:
            ctx.require(Permissions.APPLY_DISCOUNT)

        if warehouse_id is None and doc_type.affects_stock:
            default_wh = self._inventory.default_warehouse(session)
            if default_wh is None:
                raise ValidationError("No warehouse available for a stock document.")
            warehouse_id = default_wh.id

        document = Document(
            doc_type_code=doc_type_code,
            number=next_number(session, Document, doc_type.number_sequence or "DOC"),
            status=DocumentStatusCode.DRAFT.value,
            party_id=party_id,
            warehouse_id=warehouse_id,
            doc_date=doc_date or date.today(),
            currency=currency,
            notes=notes,
            extra_data=extra_data,
            created_by=ctx.user_id,
        )
        session.add(document)
        session.flush()

        subtotal = money(0)
        discount_total = money(0)
        tax_total = money(0)
        grand_total = money(0)
        for item_line in lines:
            unit_cost = money(item_line.unit_cost)
            if item_line.item_id and unit_cost == 0:
                item = session.get(Item, item_line.item_id)
                if item is not None:
                    unit_cost = item.cost_price
            line_total = item_line.line_total()
            session.add(
                DocumentLine(
                    document_id=document.id,
                    item_id=item_line.item_id,
                    variant_id=item_line.variant_id,
                    description=item_line.description,
                    quantity=money(item_line.quantity),
                    unit_price=money(item_line.unit_price),
                    discount=money(item_line.discount),
                    tax=money(item_line.tax),
                    line_total=line_total,
                    unit_cost=unit_cost,
                    batch_number=item_line.batch_number,
                    expiry_date=item_line.expiry_date,
                    serial_number=item_line.serial_number,
                    extra_data=item_line.extra_data,
                )
            )
            subtotal += money(money(item_line.quantity) * money(item_line.unit_price))
            discount_total += money(item_line.discount)
            tax_total += money(item_line.tax)
            grand_total += line_total

        document.subtotal = money(subtotal)
        document.discount_total = money(discount_total)
        document.tax_total = money(tax_total)
        document.grand_total = money(grand_total)
        session.flush()

        self._audit.log(
            session, ctx, "CREATE", "document", document.id,
            new_values={"type": doc_type_code, "total": str(grand_total)},
        )

        if not doc_type.requires_approval:
            # Orders/quotations that never post are auto-approved for workflow.
            document.status = DocumentStatusCode.APPROVED.value
            session.flush()
        return document

    # -- approval / posting ---------------------------------------------
    def approve_document(
        self,
        session: Session,
        ctx: SecurityContext,
        document_id: int,
        *,
        allow_negative_stock: bool = False,
    ) -> Document:
        ctx.require(Permissions.APPROVE)
        document = session.get(Document, document_id)
        if document is None:
            raise NotFoundError(f"Document {document_id} not found.")
        if document.status == DocumentStatusCode.APPROVED.value:
            return document
        if document.status == DocumentStatusCode.CANCELLED.value:
            raise DomainRuleError("Cannot approve a cancelled document.")

        doc_type = self._doc_type(session, document.doc_type_code)

        if doc_type.affects_stock and doc_type.stock_direction != 0:
            self._post_stock(session, document, doc_type, allow_negative_stock)

        document.status = DocumentStatusCode.APPROVED.value
        document.approved_by = ctx.user_id
        document.approved_at = datetime.now(timezone.utc).replace(tzinfo=None)
        session.flush()
        self._audit.log(session, ctx, "APPROVE", "document", document.id)
        return document

    def _post_stock(
        self,
        session: Session,
        document: Document,
        doc_type: DocumentType,
        allow_negative: bool,
    ) -> None:
        direction = doc_type.stock_direction  # +1 in, -1 out
        for line in document.lines:
            if line.item_id is None:
                continue
            item = session.get(Item, line.item_id)
            if item is None or not item.track_stock or item.is_service:
                continue
            qty = money(line.quantity)
            if direction < 0 and not allow_negative:
                on_hand = self._inventory.stock_on_hand(
                    session, item.id, document.warehouse_id
                )
                self._inventory.require_available(on_hand, qty, item.name)
            self._inventory.record_movement(
                session,
                item_id=item.id,
                warehouse_id=document.warehouse_id,
                quantity=qty * direction,
                unit_cost=line.unit_cost,
                reason=document.doc_type_code.lower(),
                document_id=document.id,
                variant_id=line.variant_id,
                batch_number=line.batch_number,
                expiry_date=line.expiry_date,
                serial_number=line.serial_number,
            )

    # -- cancellation ----------------------------------------------------
    def cancel_document(
        self, session: Session, ctx: SecurityContext, document_id: int
    ) -> Document:
        ctx.require(Permissions.CANCEL)
        document = session.get(Document, document_id)
        if document is None:
            raise NotFoundError(f"Document {document_id} not found.")
        if document.status == DocumentStatusCode.CANCELLED.value:
            return document

        doc_type = self._doc_type(session, document.doc_type_code)
        was_approved = document.status == DocumentStatusCode.APPROVED.value

        if was_approved and doc_type.affects_stock and doc_type.reverses_on_cancel:
            # Reverse each posted movement instead of deleting history.
            for line in document.lines:
                if line.item_id is None:
                    continue
                item = session.get(Item, line.item_id)
                if item is None or not item.track_stock or item.is_service:
                    continue
                self._inventory.record_movement(
                    session,
                    item_id=item.id,
                    warehouse_id=document.warehouse_id,
                    quantity=money(line.quantity) * -doc_type.stock_direction,
                    unit_cost=line.unit_cost,
                    reason=f"cancel_{document.doc_type_code.lower()}",
                    document_id=document.id,
                )

        document.status = DocumentStatusCode.CANCELLED.value
        session.flush()
        self._audit.log(session, ctx, "CANCEL", "document", document.id)
        return document

    # -- deletion (drafts only) -----------------------------------------
    def delete_document(
        self, session: Session, ctx: SecurityContext, document_id: int
    ) -> None:
        ctx.require(Permissions.DELETE)
        document = session.get(Document, document_id)
        if document is None:
            raise NotFoundError(f"Document {document_id} not found.")
        if document.status != DocumentStatusCode.DRAFT.value:
            raise DomainRuleError(
                "Approved or cancelled documents cannot be deleted; cancel instead."
            )
        document.soft_delete()
        session.flush()
        self._audit.log(session, ctx, "DELETE", "document", document.id)
