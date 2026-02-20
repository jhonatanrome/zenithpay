import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, JSON, Numeric, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Settlement(Base):
    __tablename__ = "settlements"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    psp_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("psps.id", ondelete="RESTRICT"), nullable=False)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="PENDING")
    raw_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    psp: Mapped["PSP"] = relationship("PSP", lazy="joined")  # type: ignore[name-defined]
    items: Mapped[list["SettlementItem"]] = relationship("SettlementItem", back_populates="settlement", lazy="select")


class SettlementItem(Base):
    __tablename__ = "settlement_items"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    settlement_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("settlements.id", ondelete="CASCADE"), nullable=False, index=True)
    external_transaction_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    fee: Mapped[Decimal | None] = mapped_column(Numeric(18, 6), nullable=True)
    net: Mapped[Decimal | None] = mapped_column(Numeric(18, 6), nullable=True)
    raw_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    settlement: Mapped["Settlement"] = relationship("Settlement", back_populates="items")
