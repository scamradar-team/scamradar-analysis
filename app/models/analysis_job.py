import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import Index, text, DateTime, Enum as SQLAlchemyEnum, ForeignKey, JSON, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class AnalysisJobStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"
    __table_args__ = (
        Index("uq_analysis_job_active_case", "case_id", unique=True,
              postgresql_where=text("status IN ('PENDING', 'RUNNING')"),
              sqlite_where=text("status IN ('PENDING', 'RUNNING')")),
        UniqueConstraint("account_id", "idempotency_key", name="uq_analysis_job_account_idempotency"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    account_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    case_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=True, index=True
    )
    idempotency_key: Mapped[str] = mapped_column(String(255), nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[AnalysisJobStatus] = mapped_column(
        SQLAlchemyEnum(
            AnalysisJobStatus, name="analysis_job_status", native_enum=False, create_constraint=True
        ), nullable=False,
        default=AnalysisJobStatus.PENDING,
    )
    attempt_count: Mapped[int] = mapped_column(nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(nullable=False, default=3)
    failure_code: Mapped[str | None] = mapped_column(String(64))
    request_payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    report: Mapped["AnalysisReport | None"] = relationship(
        back_populates="job", uselist=False, cascade="all, delete-orphan"
    )


from app.models.analysis_report import AnalysisReport
