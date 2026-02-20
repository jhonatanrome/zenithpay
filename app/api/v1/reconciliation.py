import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.reconciliation import (
    ReconciliationItemRead,
    ReconciliationReportRead,
    ReconciliationRunRequest,
)
from app.services import reconciliation_service

router = APIRouter()


@router.post("/run", response_model=ReconciliationReportRead, status_code=201)
async def run_reconciliation(data: ReconciliationRunRequest, db: AsyncSession = Depends(get_db)):
    return await reconciliation_service.run_reconciliation_for_settlement(db, data.settlement_id)


@router.get("/reports", response_model=list[ReconciliationReportRead])
async def list_reports(db: AsyncSession = Depends(get_db)):
    return await reconciliation_service.list_reports(db)


@router.get("/reports/{report_id}", response_model=ReconciliationReportRead)
async def get_report(report_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    report = await reconciliation_service.get_report(db, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Reconciliation report not found")
    return report


@router.get("/reports/{report_id}/items", response_model=list[ReconciliationItemRead])
async def get_report_items(report_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    report = await reconciliation_service.get_report(db, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Reconciliation report not found")
    return await reconciliation_service.get_report_items(db, report_id)


@router.get("/reports/{report_id}/export")
async def export_report_csv(report_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    csv_content = await reconciliation_service.export_report_csv(db, report_id)

    def generate():
        yield csv_content

    return StreamingResponse(
        generate(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=reconciliation_{report_id}.csv"},
    )
