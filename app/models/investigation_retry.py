import uuid

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class InvestigationRetry(Base):
    __tablename__ = "investigation_retries"
    __table_args__ = (
        UniqueConstraint("account_id", "idempotency_key", name="uq_investigation_retry_account_key"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    account_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False,
    )
    job_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_jobs.id", ondelete="CASCADE"), nullable=False,
    )
    idempotency_key: Mapped[str] = mapped_column(String(255), nullable=False)
