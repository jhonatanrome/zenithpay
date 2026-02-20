from decimal import Decimal

import pytest

from app.adapters.stripe_adapter import StripeAdapter


@pytest.fixture
def adapter():
    return StripeAdapter()


def test_parse_json_charge(adapter):
    row = {"id": "txn_001", "amount": 1000, "currency": "usd", "type": "charge", "fee": 30, "net": 970, "created": 1704067200}
    item = adapter.parse_json_row(row)
    assert item.external_transaction_id == "txn_001"
    assert item.amount == Decimal("10.00")
    assert item.fee == Decimal("0.30")
    assert item.net == Decimal("9.70")
    assert item.currency == "USD"
    assert item.type == "charge"


def test_parse_json_refund(adapter):
    row = {"id": "re_001", "amount": 500, "currency": "usd", "type": "refund"}
    item = adapter.parse_json_row(row)
    assert item.type == "refund"
    assert item.amount == Decimal("5.00")


def test_parse_json_zero_decimal_jpy(adapter):
    row = {"id": "txn_jpy", "amount": 1000, "currency": "jpy", "type": "charge"}
    item = adapter.parse_json_row(row)
    assert item.amount == Decimal("1000")
    assert item.currency == "JPY"


def test_parse_json_zero_decimal_krw(adapter):
    row = {"id": "txn_krw", "amount": 50000, "currency": "krw", "type": "charge"}
    item = adapter.parse_json_row(row)
    assert item.amount == Decimal("50000")


def test_parse_json_payout(adapter):
    row = {"id": "po_001", "amount": 9000, "currency": "usd", "type": "payout"}
    item = adapter.parse_json_row(row)
    assert item.type == "payout"


def test_parse_json_unknown_type_maps_to_other(adapter):
    row = {"id": "misc_001", "amount": 100, "currency": "usd", "type": "unknown_exotic"}
    item = adapter.parse_json_row(row)
    assert item.type == "other"


def test_parse_csv_row(adapter):
    row = {"id": "txn_csv_001", "amount": "2000", "currency": "usd", "type": "charge", "fee": "60", "net": "1940"}
    item = adapter.parse_csv_row(row)
    assert item.external_transaction_id == "txn_csv_001"
    assert item.amount == Decimal("20.00")
    assert item.net == Decimal("19.40")


def test_parse_csv_empty_fee(adapter):
    row = {"id": "txn_csv_002", "amount": "500", "currency": "usd", "type": "refund", "fee": "", "net": ""}
    item = adapter.parse_csv_row(row)
    assert item.fee is None
    assert item.net is None


def test_parse_json_created_timestamp(adapter):
    row = {"id": "txn_ts", "amount": 100, "currency": "usd", "type": "charge", "created": 1704067200}
    item = adapter.parse_json_row(row)
    assert item.settled_at is not None
    assert item.settled_at.year == 2024


def test_raw_data_preserved(adapter):
    row = {"id": "txn_raw", "amount": 100, "currency": "usd", "type": "charge", "extra_field": "extra_value"}
    item = adapter.parse_json_row(row)
    assert item.raw_data == row
