import base64
import csv
import io
import uuid
from datetime import date

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_adapter
from app.models.settlement import Settlement, SettlementItem
from app.schemas.settlement import SettlementIngest


async def ingest_settlement(db: AsyncSession, data: SettlementIngest) -> Settlement:
    from app.services.psp_service import get_psp_by_slug

    psp = await get_psp_by_slug(db, data.psp_slug)
    if psp is None:
        raise HTTPException(status_code=404, detail=f"PSP with slug '{data.psp_slug}' not found")

    adapter = get_adapter(data.psp_slug)

    raw_rows: list[dict] = []
    parsed_items = []

    if data.json_data is not None:
        raw_rows = data.json_data
        for row in raw_rows:
            parsed_items.append(adapter.parse_json_row(row))
    elif data.csv_data is not None:
        csv_bytes = base64.b64decode(data.csv_data)
        reader = csv.DictReader(io.StringIO(csv_bytes.decode("utf-8")))
        for row in reader:
            raw_rows.append(dict(row))
            parsed_items.append(adapter.parse_csv_row(dict(row)))
    else:
        raise HTTPException(status_code=422, detail="Either json_data or csv_data must be provided")

    settlement = Settlement(
        psp_id=psp.id,
        period_start=data.period_start,
        period_end=data.period_end,
        status="COMPLETED",
        raw_payload={"rows": raw_rows},
    )
    db.add(settlement)
    await db.flush()

    for item_schema in parsed_items:
        item = SettlementItem(
            settlement_id=settlement.id,
            external_transaction_id=item_schema.external_transaction_id,
            amount=item_schema.amount,
            currency=item_schema.currency,
            type=item_schema.type,
            fee=item_schema.fee,
            net=item_schema.net,
            settled_at=item_schema.settled_at,
            raw_data=item_schema.raw_data,
        )
        db.add(item)

    await db.commit()
    await db.refresh(settlement)
    return settlement


async def list_settlements(
    db: AsyncSession,
    psp_slug: str | None = None,
    status: str | None = None,
    period_start: date | None = None,
    period_end: date | None = None,
) -> list[Settlement]:
    stmt = select(Settlement)
    if psp_slug is not None:
        from app.models.psp import PSP
        stmt = stmt.join(PSP, Settlement.psp_id == PSP.id).where(PSP.slug == psp_slug)
    if status is not None:
        stmt = stmt.where(Settlement.status == status)
    if period_start is not None:
        stmt = stmt.where(Settlement.period_start >= period_start)
    if period_end is not None:
        stmt = stmt.where(Settlement.period_end <= period_end)
    stmt = stmt.order_by(Settlement.created_at.desc())
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_settlement(db: AsyncSession, settlement_id: uuid.UUID) -> Settlement | None:
    result = await db.execute(select(Settlement).where(Settlement.id == settlement_id))
    return result.scalar_one_or_none()


async def get_settlement_items(db: AsyncSession, settlement_id: uuid.UUID) -> list[SettlementItem]:
    result = await db.execute(
        select(SettlementItem)
        .where(SettlementItem.settlement_id == settlement_id)
        .order_by(SettlementItem.settled_at)
    )
    return list(result.scalars().all())
