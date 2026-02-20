import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class ReconciliationRunRequest(BaseModel):
    settlement_id: uuid.UUID


class ReconciliationItemRead(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    report_id: uuid.UUID
    settlement_item_id: uuid.UUID | None
    internal_transaction_id: uuid.UUID | None
    status: str
    amount_difference: Decimal | None


class ReconciliationReportRead(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    settlement_id: uuid.UUID
    status: str
    matched_count: int
    unmatched_count: int
    missing_internal_count: int
    missing_psp_count: int
    amount_mismatch_count: int
    discrepancy_amount: Decimal
    created_at: datetime
    completed_at: datetime | None
