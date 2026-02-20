from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.psp import PSPCreate, PSPRead
from app.services import psp_service

router = APIRouter()


@router.get("", response_model=list[PSPRead])
async def list_psps(db: AsyncSession = Depends(get_db)):
    return await psp_service.list_psps(db)


@router.post("", response_model=PSPRead, status_code=201)
async def create_psp(data: PSPCreate, db: AsyncSession = Depends(get_db)):
    existing = await psp_service.get_psp_by_slug(db, data.slug)
    if existing is not None:
        raise HTTPException(status_code=409, detail=f"PSP with slug '{data.slug}' already exists")
    return await psp_service.create_psp(db, data)
