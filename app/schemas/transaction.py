import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class TransactionCreate(BaseModel):
    transaction_id: str
    amount: Decimal
    currency: str
    type: str
    status: str = "COMPLETED"


class TransactionRead(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    transaction_id: str
    amount: Decimal
    currency: str
    type: str
    status: str
    created_at: datetime
