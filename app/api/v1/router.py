from fastapi import APIRouter

from app.api.v1 import psps, reconciliation, settlements, transactions

router = APIRouter()
router.include_router(psps.router, prefix="/psps", tags=["PSPs"])
router.include_router(settlements.router, prefix="/settlements", tags=["Settlements"])
router.include_router(transactions.router, prefix="/transactions", tags=["Transactions"])
router.include_router(reconciliation.router, prefix="/reconciliation", tags=["Reconciliation"])
