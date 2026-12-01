import uuid

from sqlalchemy import ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class SemesterAttempt(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "semester_attempts"
    __table_args__ = (
        UniqueConstraint(
            "enrollment_id",
            "academic_period_id",
            "examination_session_id",
            name="uq_semester_attempt_unique",
        ),
    )

    enrollment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("enrollments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    academic_period_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_periods.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    examination_session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("examination_sessions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(32), default="published", nullable=False)


class Grade(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "grades"
    __table_args__ = (
        UniqueConstraint(
            "semester_attempt_id",
            "class_course_id",
            name="uq_grade_attempt_course",
        ),
    )

    semester_attempt_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("semester_attempts.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    class_course_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("class_courses.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    mark: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    grade_status: Mapped[str | None] = mapped_column(String(32), nullable=True)


class SemesterResult(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "semester_results"

    semester_attempt_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("semester_attempts.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )
    total: Mapped[float | None] = mapped_column(Numeric(8, 2), nullable=True)
    average: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    earned_credits: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    decision: Mapped[str | None] = mapped_column(String(120), nullable=True)


class AnnualSummary(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "annual_summaries"
    __table_args__ = (
        UniqueConstraint("enrollment_id", name="uq_annual_summary_enrollment"),
    )

    enrollment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("enrollments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    semester_1_average: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    semester_2_average: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    annual_average: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    source_import_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("imports.id", ondelete="SET NULL"),
        nullable=True,
    )
