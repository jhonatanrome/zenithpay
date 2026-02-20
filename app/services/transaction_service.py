from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.transaction import InternalTransaction
from app.schemas.transaction import TransactionCreate


async def create_transaction(db: AsyncSession, data: TransactionCreate) -> InternalTransaction:
    txn = InternalTransaction(
        transaction_id=data.transaction_id,
        amount=data.amount,
        currency=data.currency,
        type=data.type,
        status=data.status,
    )
    db.add(txn)
    await db.commit()
    await db.refresh(txn)
    return txn


async def list_transactions(db: AsyncSession) -> list[InternalTransaction]:
    result = await db.execute(select(InternalTransaction).order_by(InternalTransaction.created_at.desc()))
    return list(result.scalars().all())
