import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.settlement import SettlementIngest, SettlementItemRead, SettlementRead
from app.services import settlement_service

router = APIRouter()


@router.post("/ingest", response_model=SettlementRead, status_code=201)
async def ingest_settlement(data: SettlementIngest, db: AsyncSession = Depends(get_db)):
    return await settlement_service.ingest_settlement(db, data)


@router.get("", response_model=list[SettlementRead])
async def list_settlements(
    psp: str | None = Query(None, description="Filter by PSP slug"),
    status: str | None = Query(None),
    period_start: date | None = Query(None),
    period_end: date | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    return await settlement_service.list_settlements(db, psp_slug=psp, status=status, period_start=period_start, period_end=period_end)


@router.get("/{settlement_id}", response_model=SettlementRead)
async def get_settlement(settlement_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    settlement = await settlement_service.get_settlement(db, settlement_id)
    if settlement is None:
        raise HTTPException(status_code=404, detail="Settlement not found")
    return settlement


@router.get("/{settlement_id}/items", response_model=list[SettlementItemRead])
async def get_settlement_items(settlement_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    settlement = await settlement_service.get_settlement(db, settlement_id)
    if settlement is None:
        raise HTTPException(status_code=404, detail="Settlement not found")
    return await settlement_service.get_settlement_items(db, settlement_id)
