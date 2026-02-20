import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ReconciliationReport(Base):
    __tablename__ = "reconciliation_reports"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    settlement_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("settlements.id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="PENDING")
    matched_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unmatched_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    missing_internal_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    missing_psp_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    amount_mismatch_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    discrepancy_amount: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False, default=Decimal("0"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    items: Mapped[list["ReconciliationItem"]] = relationship("ReconciliationItem", back_populates="report", lazy="select")


class ReconciliationItem(Base):
    __tablename__ = "reconciliation_items"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("reconciliation_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    settlement_item_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("settlement_items.id", ondelete="SET NULL"), nullable=True)
    internal_transaction_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("internal_transactions.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    amount_difference: Mapped[Decimal | None] = mapped_column(Numeric(18, 6), nullable=True)

    report: Mapped["ReconciliationReport"] = relationship("ReconciliationReport", back_populates="items")
