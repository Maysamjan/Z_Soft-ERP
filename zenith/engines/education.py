"""Education management engine.

Students, teachers and parents are universal parties. This engine wires the
academic tables (years, classes, enrollment, attendance, exams, results) to the
shared party + payment + document engines. Fees reuse the document engine: a
fee charge is an ``INCOME`` document and a fee payment is a receipt, so
outstanding balances fall out of the same reporting as everything else.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from zenith.app.constants import DocumentTypeCode, PartyRoleCode
from zenith.core.authorization import Permissions
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.database.base import money
from zenith.core.errors import NotFoundError
from zenith.core.models.documents import Document
from zenith.modules.documents import DocumentService, LineInput
from zenith.modules.education.models import (
    AcademicClass,
    AcademicYear,
    AttendanceRecord,
    Enrollment,
    Exam,
    ExamResult,
)
from zenith.modules.parties import PartyService
from zenith.modules.payments import PaymentService


class EducationEngine:
    def __init__(
        self,
        parties: PartyService | None = None,
        documents: DocumentService | None = None,
        payments: PaymentService | None = None,
    ) -> None:
        self.parties = parties or PartyService()
        self.documents = documents or DocumentService()
        self.payments = payments or PaymentService()

    # -- setup -----------------------------------------------------------
    def create_year(
        self, session: Session, ctx: SecurityContext, name: str, is_current: bool = True
    ) -> AcademicYear:
        ctx.require(Permissions.CREATE)
        year = AcademicYear(name=name, is_current=is_current)
        session.add(year)
        session.flush()
        return year

    def create_class(
        self, session: Session, ctx: SecurityContext, *, name: str,
        year_id: int | None = None, teacher_id: int | None = None,
        fee_amount: Decimal | int | str = 0,
    ) -> AcademicClass:
        ctx.require(Permissions.CREATE)
        klass = AcademicClass(
            name=name, academic_year_id=year_id, teacher_party_id=teacher_id,
            fee_amount=money(fee_amount),
        )
        session.add(klass)
        session.flush()
        return klass

    def register_student(
        self, session: Session, ctx: SecurityContext, name: str, phone: str | None = None
    ):
        return self.parties.create(
            session, ctx, name=name, roles=[PartyRoleCode.STUDENT.value], phone=phone
        )

    def register_teacher(self, session: Session, ctx: SecurityContext, name: str):
        return self.parties.create(
            session, ctx, name=name,
            roles=[PartyRoleCode.TEACHER.value, PartyRoleCode.EMPLOYEE.value],
        )

    # -- academic workflow ----------------------------------------------
    def enroll(
        self, session: Session, ctx: SecurityContext, *,
        student_id: int, class_id: int, enrolled_on: date | None = None,
    ) -> Enrollment:
        ctx.require(Permissions.CREATE)
        enrollment = Enrollment(
            student_party_id=student_id, class_id=class_id,
            enrolled_on=enrolled_on or date.today(),
        )
        session.add(enrollment)
        session.flush()
        return enrollment

    def mark_attendance(
        self, session: Session, ctx: SecurityContext, *,
        enrollment_id: int, record_date: date | None = None, status: str = "present",
    ) -> AttendanceRecord:
        ctx.require(Permissions.CREATE)
        record = AttendanceRecord(
            enrollment_id=enrollment_id, record_date=record_date or date.today(),
            status=status,
        )
        session.add(record)
        session.flush()
        return record

    def create_exam(
        self, session: Session, ctx: SecurityContext, *,
        class_id: int, name: str, max_marks: Decimal | int | str = 100,
        exam_date: date | None = None,
    ) -> Exam:
        ctx.require(Permissions.CREATE)
        exam = Exam(
            class_id=class_id, name=name, max_marks=money(max_marks), exam_date=exam_date
        )
        session.add(exam)
        session.flush()
        return exam

    def record_result(
        self, session: Session, ctx: SecurityContext, *,
        exam_id: int, student_id: int, marks: Decimal | int | str,
    ) -> ExamResult:
        ctx.require(Permissions.CREATE)
        result = ExamResult(
            exam_id=exam_id, student_party_id=student_id, marks=money(marks)
        )
        session.add(result)
        session.flush()
        return result

    # -- fees ------------------------------------------------------------
    def charge_fee(
        self, session: Session, ctx: SecurityContext, *,
        student_id: int, amount: Decimal | int | str, description: str = "Tuition fee",
    ) -> Document:
        return self.documents.create_document(
            session, ctx, doc_type_code=DocumentTypeCode.INCOME.value,
            party_id=student_id,
            lines=[LineInput(description=description, quantity=1, unit_price=amount)],
        )

    def pay_fee(
        self, session: Session, ctx: SecurityContext, *,
        student_id: int, account_id: int, amount: Decimal | int | str,
        fee_document_id: int | None = None,
    ):
        return self.payments.record(
            session, ctx, direction="RECEIPT", account_id=account_id,
            amount=amount, party_id=student_id, document_id=fee_document_id,
        )

    def outstanding_fee(self, session: Session, student_id: int) -> Decimal:
        charged = money(0)
        stmt = select(Document).where(
            Document.doc_type_code == DocumentTypeCode.INCOME.value,
            Document.party_id == student_id,
            Document.is_deleted.is_(False),
        )
        for doc in session.execute(stmt).scalars():
            charged += money(doc.grand_total) - money(doc.paid_total)
        return charged
