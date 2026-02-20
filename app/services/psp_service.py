from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.psp import PSP
from app.schemas.psp import PSPCreate


async def create_psp(db: AsyncSession, data: PSPCreate) -> PSP:
    psp = PSP(name=data.name, slug=data.slug, config=data.config)
    db.add(psp)
    await db.commit()
    await db.refresh(psp)
    return psp


async def list_psps(db: AsyncSession) -> list[PSP]:
    result = await db.execute(select(PSP).order_by(PSP.created_at))
    return list(result.scalars().all())


async def get_psp_by_slug(db: AsyncSession, slug: str) -> PSP | None:
    result = await db.execute(select(PSP).where(PSP.slug == slug))
    return result.scalar_one_or_none()
