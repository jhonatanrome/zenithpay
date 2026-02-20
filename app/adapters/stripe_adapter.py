from datetime import datetime, timezone
from decimal import Decimal

from app.adapters.base import BasePSPAdapter
from app.schemas.settlement import SettlementItemSchema

# Currencies that are not divided by 100 (zero-decimal)
ZERO_DECIMAL_CURRENCIES = {
    "BIF", "CLP", "DJF", "GNF", "JPY", "KMF", "KRW", "MGA",
    "PYG", "RWF", "UGX", "VND", "VUV", "XAF", "XOF", "XPF",
}

STRIPE_TYPE_MAP = {
    "charge": "charge",
    "payment": "charge",
    "refund": "refund",
    "payout": "payout",
    "stripe_fee": "fee",
    "fee": "fee",
    "adjustment": "adjustment",
    "transfer": "charge",
    "transfer_reversal": "refund",
}


def _to_decimal(amount_minor: int | str | float, currency: str) -> Decimal:
    currency_upper = str(currency).upper()
    value = Decimal(str(amount_minor))
    if currency_upper in ZERO_DECIMAL_CURRENCIES:
        return value
    return value / Decimal("100")


def _map_type(stripe_type: str) -> str:
    return STRIPE_TYPE_MAP.get(stripe_type.lower(), "other")


def _parse_datetime(value: str | int | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, int):
        return datetime.fromtimestamp(value, tz=timezone.utc)
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


class StripeAdapter(BasePSPAdapter):
    def parse_json_row(self, row: dict) -> SettlementItemSchema:
        currency = str(row.get("currency", "USD")).upper()
        amount = _to_decimal(row.get("amount", 0), currency)
        fee = _to_decimal(row.get("fee", 0), currency) if row.get("fee") is not None else None
        net = _to_decimal(row.get("net", 0), currency) if row.get("net") is not None else None

        return SettlementItemSchema(
            external_transaction_id=str(row["id"]),
            amount=amount,
            currency=currency,
            type=_map_type(str(row.get("type", "charge"))),
            fee=fee,
            net=net,
            settled_at=_parse_datetime(row.get("created") or row.get("available_on")),
            raw_data=row,
        )

    def parse_csv_row(self, row: dict) -> SettlementItemSchema:
        currency = str(row.get("currency", "USD")).upper()
        amount = _to_decimal(row.get("amount", 0), currency)
        fee_raw = row.get("fee") or row.get("fee_amount")
        net_raw = row.get("net") or row.get("net_amount")
        fee = _to_decimal(fee_raw, currency) if fee_raw not in (None, "", "null") else None
        net = _to_decimal(net_raw, currency) if net_raw not in (None, "", "null") else None

        txn_id = row.get("id") or row.get("balance_transaction_id") or row.get("transaction_id", "")
        txn_type = row.get("type") or row.get("reporting_category", "charge")
        created = row.get("created") or row.get("available_on") or row.get("created_utc")

        return SettlementItemSchema(
            external_transaction_id=str(txn_id),
            amount=amount,
            currency=currency,
            type=_map_type(str(txn_type)),
            fee=fee,
            net=net,
            settled_at=_parse_datetime(created),
            raw_data=dict(row),
        )
