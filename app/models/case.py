from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.account import Account


class Case(Base):
    __tablename__ = "cases"
    __table_args__ = (
        CheckConstraint("is_private = true", name="case_private_constraint"),
        CheckConstraint("status IN ('PENDING','ANALYZING','COMPLETED','FAILED')", name="case_status_constraint"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str] = mapped_column(String(2000), nullable=False)
    offer_text: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    offer_url: Mapped[str | None] = mapped_column(String(2048))
    declared_seller: Mapped[str] = mapped_column(String(200), nullable=False, default="", server_default="")
    domain: Mapped[str | None] = mapped_column(String(253))
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="PENDING", server_default="PENDING")
    is_private: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    account_id: Mapped[str] = mapped_column(String(36), ForeignKey("accounts.id"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    account: Mapped["Account"] = relationship(back_populates="cases")
