import uuid
from decimal import Decimal

import pytest

from app.models.reconciliation import ReconciliationReport
from app.models.settlement import SettlementItem
from app.models.transaction import InternalTransaction
from app.reconciliation.engine import (
    STATUS_AMOUNT_MISMATCH,
    STATUS_MATCHED,
    STATUS_MISSING_INTERNAL,
    STATUS_MISSING_IN_PSP,
    run_reconciliation,
)


def make_report():
    return ReconciliationReport(id=uuid.uuid4(), settlement_id=uuid.uuid4())


def make_si(ext_id: str, amount: Decimal, net: Decimal | None = None) -> SettlementItem:
    return SettlementItem(
        id=uuid.uuid4(),
        settlement_id=uuid.uuid4(),
        external_transaction_id=ext_id,
        amount=amount,
        currency="USD",
        type="charge",
        net=net,
    )


def make_txn(txn_id: str, amount: Decimal) -> InternalTransaction:
    return InternalTransaction(
        id=uuid.uuid4(),
        transaction_id=txn_id,
        amount=amount,
        currency="USD",
        type="charge",
    )


def test_all_matched():
    report = make_report()
    items = [make_si("txn_001", Decimal("10.00"), net=Decimal("9.70"))]
    txns = [make_txn("txn_001", Decimal("9.70"))]
    result = run_reconciliation(report, items, txns)
    assert result.matched_count == 1
    assert result.amount_mismatch_count == 0
    assert result.missing_internal_count == 0
    assert result.missing_psp_count == 0
    assert result.items[0].status == STATUS_MATCHED


def test_amount_mismatch():
    report = make_report()
    items = [make_si("txn_002", Decimal("10.00"), net=Decimal("10.00"))]
    txns = [make_txn("txn_002", Decimal("5.00"))]
    result = run_reconciliation(report, items, txns)
    assert result.amount_mismatch_count == 1
    assert result.discrepancy_amount == Decimal("5.00")
    assert result.items[0].status == STATUS_AMOUNT_MISMATCH


def test_missing_internal():
    report = make_report()
    items = [make_si("txn_003", Decimal("10.00"))]
    txns = []
    result = run_reconciliation(report, items, txns)
    assert result.missing_internal_count == 1
    assert result.items[0].status == STATUS_MISSING_INTERNAL


def test_missing_in_psp():
    report = make_report()
    items = []
    txns = [make_txn("txn_004", Decimal("10.00"))]
    result = run_reconciliation(report, items, txns)
    assert result.missing_psp_count == 1
    assert result.items[0].status == STATUS_MISSING_IN_PSP


def test_tolerance_boundary():
    report = make_report()
    # Exactly at tolerance (0.01) → MATCHED
    items = [make_si("txn_tol", Decimal("10.00"), net=Decimal("10.00"))]
    txns = [make_txn("txn_tol", Decimal("9.99"))]
    result = run_reconciliation(report, items, txns)
    assert result.items[0].status == STATUS_MATCHED

    # Just over tolerance (0.011) → AMOUNT_MISMATCH
    report2 = make_report()
    items2 = [make_si("txn_tol2", Decimal("10.00"), net=Decimal("10.00"))]
    txns2 = [make_txn("txn_tol2", Decimal("9.989"))]
    result2 = run_reconciliation(report2, items2, txns2)
    assert result2.items[0].status == STATUS_AMOUNT_MISMATCH


def test_unmatched_count_is_sum():
    report = make_report()
    items = [
        make_si("m1", Decimal("10.00"), net=Decimal("10.00")),
        make_si("mm1", Decimal("10.00"), net=Decimal("10.00")),
        make_si("mi1", Decimal("10.00")),
    ]
    txns = [
        make_txn("m1", Decimal("10.00")),
        make_txn("mm1", Decimal("5.00")),
        make_txn("extra_txn", Decimal("3.00")),
    ]
    result = run_reconciliation(report, items, txns)
    assert result.matched_count == 1
    assert result.amount_mismatch_count == 1
    assert result.missing_internal_count == 1
    assert result.missing_psp_count == 1
    assert result.unmatched_count == 3


def test_uses_net_for_comparison_when_available():
    """When net is set, net is compared against internal amount (not gross amount)."""
    report = make_report()
    # amount=100, net=9.70 → compare 9.70 vs 9.70 → MATCHED
    items = [make_si("txn_net", Decimal("100.00"), net=Decimal("9.70"))]
    txns = [make_txn("txn_net", Decimal("9.70"))]
    result = run_reconciliation(report, items, txns)
    assert result.items[0].status == STATUS_MATCHED


def test_empty_both():
    report = make_report()
    result = run_reconciliation(report, [], [])
    assert result.matched_count == 0
    assert result.unmatched_count == 0
    assert len(result.items) == 0
