import uuid
from datetime import datetime

from pydantic import BaseModel


class PSPCreate(BaseModel):
    name: str
    slug: str
    config: dict | None = None


class PSPRead(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    name: str
    slug: str
    config: dict | None
    created_at: datetime
