"""Retail & wholesale engine.

Composes the document, inventory and payment services into the everyday retail
workflow: purchase (stock in) and sale (stock out), each posted atomically. It
adds no new persistence — it is orchestration only — which is why all 14 retail
profiles share it.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from zenith.app.constants import DocumentTypeCode
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.models.documents import Document
from zenith.modules.documents import DocumentService, LineInput
from zenith.modules.payments import PaymentService


class RetailEngine:
    def __init__(
        self,
        documents: DocumentService | None = None,
        payments: PaymentService | None = None,
    ) -> None:
        self.documents = documents or DocumentService()
        self.payments = payments or PaymentService()

    def purchase(
        self,
        session: Session,
        ctx: SecurityContext,
        *,
        supplier_id: int | None,
        lines: list[LineInput],
        warehouse_id: int | None = None,
        doc_date: date | None = None,
        approve: bool = True,
    ) -> Document:
        doc = self.documents.create_document(
            session, ctx, doc_type_code=DocumentTypeCode.PURCHASE.value,
            party_id=supplier_id, lines=lines, warehouse_id=warehouse_id,
            doc_date=doc_date,
        )
        if approve:
            self.documents.approve_document(session, ctx, doc.id)
        return doc

    def sale(
        self,
        session: Session,
        ctx: SecurityContext,
        *,
        customer_id: int | None,
        lines: list[LineInput],
        warehouse_id: int | None = None,
        doc_date: date | None = None,
        approve: bool = True,
        allow_negative_stock: bool = False,
    ) -> Document:
        doc = self.documents.create_document(
            session, ctx, doc_type_code=DocumentTypeCode.SALE.value,
            party_id=customer_id, lines=lines, warehouse_id=warehouse_id,
            doc_date=doc_date,
        )
        if approve:
            self.documents.approve_document(
                session, ctx, doc.id, allow_negative_stock=allow_negative_stock
            )
        return doc

    def sale_return(
        self,
        session: Session,
        ctx: SecurityContext,
        *,
        customer_id: int | None,
        lines: list[LineInput],
        original_document_id: int | None = None,
        warehouse_id: int | None = None,
        approve: bool = True,
    ) -> Document:
        """Return sold goods: stock comes back in, customer is credited."""
        doc = self.documents.create_document(
            session, ctx, doc_type_code=DocumentTypeCode.SALE_RETURN.value,
            party_id=customer_id, lines=lines, warehouse_id=warehouse_id,
        )
        if original_document_id is not None:
            doc.reversal_of_id = original_document_id
        if approve:
            self.documents.approve_document(session, ctx, doc.id)
        return doc

    def purchase_return(
        self,
        session: Session,
        ctx: SecurityContext,
        *,
        supplier_id: int | None,
        lines: list[LineInput],
        original_document_id: int | None = None,
        warehouse_id: int | None = None,
        approve: bool = True,
    ) -> Document:
        """Return purchased goods to a supplier: stock goes out."""
        doc = self.documents.create_document(
            session, ctx, doc_type_code=DocumentTypeCode.PURCHASE_RETURN.value,
            party_id=supplier_id, lines=lines, warehouse_id=warehouse_id,
        )
        if original_document_id is not None:
            doc.reversal_of_id = original_document_id
        if approve:
            self.documents.approve_document(session, ctx, doc.id)
        return doc

    def receive_payment(
        self,
        session: Session,
        ctx: SecurityContext,
        *,
        account_id: int,
        amount: Decimal | int | str,
        customer_id: int | None = None,
        document_id: int | None = None,
        method: str = "cash",
    ):
        return self.payments.record(
            session, ctx, direction="RECEIPT", account_id=account_id,
            amount=amount, party_id=customer_id, document_id=document_id, method=method,
        )
