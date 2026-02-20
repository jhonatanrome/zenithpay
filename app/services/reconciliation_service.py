import csv
import io
import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.reconciliation import ReconciliationItem, ReconciliationReport
from app.models.settlement import Settlement, SettlementItem
from app.models.transaction import InternalTransaction
from app.reconciliation.engine import apply_result_to_report, run_reconciliation


async def run_reconciliation_for_settlement(db: AsyncSession, settlement_id: uuid.UUID) -> ReconciliationReport:
    # Verify settlement exists
    settlement_result = await db.execute(select(Settlement).where(Settlement.id == settlement_id))
    settlement = settlement_result.scalar_one_or_none()
    if settlement is None:
        raise HTTPException(status_code=404, detail="Settlement not found")

    # Check idempotency: if a COMPLETED report already exists, raise error
    existing_result = await db.execute(
        select(ReconciliationReport)
        .where(ReconciliationReport.settlement_id == settlement_id)
        .where(ReconciliationReport.status == "COMPLETED")
    )
    if existing_result.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=409,
            detail="A completed reconciliation report already exists for this settlement. Delete it before re-running.",
        )

    # Create report
    report = ReconciliationReport(settlement_id=settlement_id, status="PROCESSING")
    db.add(report)
    await db.flush()

    # Fetch settlement items
    si_result = await db.execute(
        select(SettlementItem).where(SettlementItem.settlement_id == settlement_id)
    )
    settlement_items = list(si_result.scalars().all())

    # Fetch internal transactions for the settlement period
    txn_result = await db.execute(
        select(InternalTransaction).where(
            InternalTransaction.created_at >= settlement.period_start,
            InternalTransaction.created_at <= settlement.period_end,
        )
    )
    internal_transactions = list(txn_result.scalars().all())

    # Run reconciliation engine
    result = run_reconciliation(report, settlement_items, internal_transactions)
    apply_result_to_report(report, result)

    # Persist reconciliation items
    for item in result.items:
        db.add(item)

    await db.commit()
    await db.refresh(report)
    return report


async def list_reports(db: AsyncSession) -> list[ReconciliationReport]:
    result = await db.execute(
        select(ReconciliationReport).order_by(ReconciliationReport.created_at.desc())
    )
    return list(result.scalars().all())


async def get_report(db: AsyncSession, report_id: uuid.UUID) -> ReconciliationReport | None:
    result = await db.execute(
        select(ReconciliationReport).where(ReconciliationReport.id == report_id)
    )
    return result.scalar_one_or_none()


async def get_report_items(db: AsyncSession, report_id: uuid.UUID) -> list[ReconciliationItem]:
    result = await db.execute(
        select(ReconciliationItem)
        .where(ReconciliationItem.report_id == report_id)
        .order_by(ReconciliationItem.status)
    )
    return list(result.scalars().all())


async def export_report_csv(db: AsyncSession, report_id: uuid.UUID) -> str:
    report = await get_report(db, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Reconciliation report not found")

    items = await get_report_items(db, report_id)

    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=["id", "report_id", "settlement_item_id", "internal_transaction_id", "status", "amount_difference"],
    )
    writer.writeheader()
    for item in items:
        writer.writerow({
            "id": str(item.id),
            "report_id": str(item.report_id),
            "settlement_item_id": str(item.settlement_item_id) if item.settlement_item_id else "",
            "internal_transaction_id": str(item.internal_transaction_id) if item.internal_transaction_id else "",
            "status": item.status,
            "amount_difference": str(item.amount_difference) if item.amount_difference is not None else "",
        })

    return output.getvalue()
