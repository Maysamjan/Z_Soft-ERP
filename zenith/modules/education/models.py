"""Education profile-specific tables.

Created only when the ``education`` profile migration runs. Students, teachers
and parents are universal *parties* (with STUDENT/TEACHER/PARENT roles); these
tables capture the academic relationships between them. Fees reuse the document
engine + payments rather than a bespoke ledger.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import Boolean, Date, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from zenith.core.database.base import Base, Money, TimestampMixin


class AcademicYear(Base, TimestampMixin):
    __tablename__ = "academic_years"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class AcademicClass(Base, TimestampMixin):
    __tablename__ = "academic_classes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    academic_year_id: Mapped[int | None] = mapped_column(
        ForeignKey("academic_years.id"), nullable=True
    )
    teacher_party_id: Mapped[int | None] = mapped_column(
        ForeignKey("parties.id"), nullable=True
    )
    fee_amount = mapped_column(Money, default=0, nullable=False)


class Enrollment(Base, TimestampMixin):
    __tablename__ = "enrollments"
    __table_args__ = (
        # A student cannot be enrolled in the same class twice.
        UniqueConstraint("student_party_id", "class_id", name="uq_enrollment"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_party_id: Mapped[int] = mapped_column(
        ForeignKey("parties.id"), nullable=False, index=True
    )
    class_id: Mapped[int] = mapped_column(
        ForeignKey("academic_classes.id"), nullable=False, index=True
    )
    enrolled_on: Mapped[date] = mapped_column(Date, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(
        ForeignKey("enrollments.id"), nullable=False, index=True
    )
    record_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="present", nullable=False)


class Exam(Base, TimestampMixin):
    __tablename__ = "exams"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    class_id: Mapped[int] = mapped_column(
        ForeignKey("academic_classes.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    max_marks = mapped_column(Money, default=100, nullable=False)
    exam_date: Mapped[date | None] = mapped_column(Date, nullable=True)


class ExamResult(Base):
    __tablename__ = "exam_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    exam_id: Mapped[int] = mapped_column(
        ForeignKey("exams.id"), nullable=False, index=True
    )
    student_party_id: Mapped[int] = mapped_column(
        ForeignKey("parties.id"), nullable=False, index=True
    )
    marks = mapped_column(Money, default=0, nullable=False)


EDUCATION_TABLES = [
    AcademicYear.__table__,
    AcademicClass.__table__,
    Enrollment.__table__,
    AttendanceRecord.__table__,
    Exam.__table__,
    ExamResult.__table__,
]
