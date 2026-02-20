import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel


class SettlementItemSchema(BaseModel):
    """Normalized DTO produced by PSP adapters."""
    external_transaction_id: str
    amount: Decimal
    currency: str
    type: str
    fee: Decimal | None = None
    net: Decimal | None = None
    settled_at: datetime | None = None
    raw_data: dict | None = None


class SettlementIngest(BaseModel):
    psp_slug: str
    period_start: date
    period_end: date
    json_data: list[dict] | None = None
    csv_data: str | None = None  # base64-encoded CSV


class SettlementItemRead(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    settlement_id: uuid.UUID
    external_transaction_id: str
    amount: Decimal
    currency: str
    type: str
    fee: Decimal | None
    net: Decimal | None
    settled_at: datetime | None


class SettlementRead(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    psp_id: uuid.UUID
    period_start: date
    period_end: date
    status: str
    created_at: datetime
    updated_at: datetime
