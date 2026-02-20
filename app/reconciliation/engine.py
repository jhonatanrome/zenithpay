from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal

from app.models.reconciliation import ReconciliationItem, ReconciliationReport
from app.models.settlement import SettlementItem
from app.models.transaction import InternalTransaction

TOLERANCE = Decimal("0.01")

STATUS_MATCHED = "MATCHED"
STATUS_AMOUNT_MISMATCH = "AMOUNT_MISMATCH"
STATUS_MISSING_INTERNAL = "MISSING_INTERNAL"
STATUS_MISSING_IN_PSP = "MISSING_IN_PSP"


@dataclass
class ReconciliationResult:
    items: list[ReconciliationItem] = field(default_factory=list)
    matched_count: int = 0
    amount_mismatch_count: int = 0
    missing_internal_count: int = 0
    missing_psp_count: int = 0
    discrepancy_amount: Decimal = Decimal("0")

    @property
    def unmatched_count(self) -> int:
        return self.amount_mismatch_count + self.missing_internal_count + self.missing_psp_count


def run_reconciliation(
    report: ReconciliationReport,
    settlement_items: list[SettlementItem],
    internal_transactions: list[InternalTransaction],
) -> ReconciliationResult:
    """
    4-state matching algorithm:
    1. MATCHED — external_transaction_id matches AND |net - amount| <= $0.01
    2. AMOUNT_MISMATCH — ID matches but amounts differ beyond tolerance
    3. MISSING_INTERNAL — SettlementItem exists but no InternalTransaction
    4. MISSING_IN_PSP — InternalTransaction in period with no SettlementItem
    """
    result = ReconciliationResult()

    # Index internal transactions by transaction_id for O(1) lookup
    internal_by_txn_id: dict[str, InternalTransaction] = {
        t.transaction_id: t for t in internal_transactions
    }

    matched_internal_ids: set[str] = set()

    for si in settlement_items:
        internal = internal_by_txn_id.get(si.external_transaction_id)

        if internal is None:
            # MISSING_INTERNAL
            result.missing_internal_count += 1
            item = ReconciliationItem(
                report_id=report.id,
                settlement_item_id=si.id,
                internal_transaction_id=None,
                status=STATUS_MISSING_INTERNAL,
                amount_difference=None,
            )
        else:
            matched_internal_ids.add(internal.transaction_id)
            # Use net if available, otherwise amount
            si_amount = si.net if si.net is not None else si.amount
            diff = abs(si_amount - internal.amount)

            if diff <= TOLERANCE:
                # MATCHED
                result.matched_count += 1
                item = ReconciliationItem(
                    report_id=report.id,
                    settlement_item_id=si.id,
                    internal_transaction_id=internal.id,
                    status=STATUS_MATCHED,
                    amount_difference=diff,
                )
            else:
                # AMOUNT_MISMATCH
                result.amount_mismatch_count += 1
                result.discrepancy_amount += diff
                item = ReconciliationItem(
                    report_id=report.id,
                    settlement_item_id=si.id,
                    internal_transaction_id=internal.id,
                    status=STATUS_AMOUNT_MISMATCH,
                    amount_difference=diff,
                )

        result.items.append(item)

    # MISSING_IN_PSP — internal transactions not matched to any settlement item
    for txn in internal_transactions:
        if txn.transaction_id not in matched_internal_ids:
            result.missing_psp_count += 1
            item = ReconciliationItem(
                report_id=report.id,
                settlement_item_id=None,
                internal_transaction_id=txn.id,
                status=STATUS_MISSING_IN_PSP,
                amount_difference=None,
            )
            result.items.append(item)

    return result


def apply_result_to_report(report: ReconciliationReport, result: ReconciliationResult) -> None:
    report.matched_count = result.matched_count
    report.unmatched_count = result.unmatched_count
    report.missing_internal_count = result.missing_internal_count
    report.missing_psp_count = result.missing_psp_count
    report.amount_mismatch_count = result.amount_mismatch_count
    report.discrepancy_amount = result.discrepancy_amount
    report.status = "COMPLETED"
    report.completed_at = datetime.now(tz=timezone.utc)
