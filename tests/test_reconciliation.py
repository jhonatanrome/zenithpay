import pytest


async def _setup_psp_and_settlement(client):
    """Create Stripe PSP and ingest a settlement with 3 items."""
    await client.post("/v1/psps", json={"name": "Stripe", "slug": "stripe"})
    ingest_resp = await client.post(
        "/v1/settlements/ingest",
        json={
            "psp_slug": "stripe",
            # Wide period ensures internal transactions (created NOW) fall inside
            "period_start": "2020-01-01",
            "period_end": "2099-12-31",
            "json_data": [
                {"id": "txn_001", "amount": 1000, "currency": "usd", "type": "charge", "fee": 30, "net": 970},
                {"id": "txn_002", "amount": 500, "currency": "usd", "type": "charge", "fee": 15, "net": 485},
                {"id": "txn_missing", "amount": 200, "currency": "usd", "type": "charge"},
            ],
        },
    )
    assert ingest_resp.status_code == 201
    return ingest_resp.json()["id"]


@pytest.mark.asyncio
async def test_run_reconciliation(client):
    settlement_id = await _setup_psp_and_settlement(client)

    # txn_001: net=9.70, internal=9.70 → MATCHED
    await client.post("/v1/transactions", json={"transaction_id": "txn_001", "amount": "9.70", "currency": "USD", "type": "charge"})
    # txn_002: net=4.85, internal=10.00 → AMOUNT_MISMATCH
    await client.post("/v1/transactions", json={"transaction_id": "txn_002", "amount": "10.00", "currency": "USD", "type": "charge"})
    # No internal for txn_missing → MISSING_INTERNAL
    # psp_missing: internal with no settlement item → MISSING_IN_PSP
    await client.post("/v1/transactions", json={"transaction_id": "txn_psp_missing", "amount": "5.00", "currency": "USD", "type": "charge"})

    response = await client.post("/v1/reconciliation/run", json={"settlement_id": settlement_id})
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "COMPLETED"
    assert data["matched_count"] == 1
    assert data["amount_mismatch_count"] == 1
    assert data["missing_internal_count"] == 1
    assert data["missing_psp_count"] == 1


@pytest.mark.asyncio
async def test_run_reconciliation_idempotency(client):
    settlement_id = await _setup_psp_and_settlement(client)
    await client.post("/v1/reconciliation/run", json={"settlement_id": settlement_id})
    response = await client.post("/v1/reconciliation/run", json={"settlement_id": settlement_id})
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_run_reconciliation_invalid_settlement(client):
    response = await client.post(
        "/v1/reconciliation/run",
        json={"settlement_id": "00000000-0000-0000-0000-000000000000"},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_list_reports(client):
    settlement_id = await _setup_psp_and_settlement(client)
    await client.post("/v1/reconciliation/run", json={"settlement_id": settlement_id})
    response = await client.get("/v1/reconciliation/reports")
    assert response.status_code == 200
    assert len(response.json()) >= 1


@pytest.mark.asyncio
async def test_get_report_not_found(client):
    response = await client.get("/v1/reconciliation/reports/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_report_items(client):
    settlement_id = await _setup_psp_and_settlement(client)
    run_resp = await client.post("/v1/reconciliation/run", json={"settlement_id": settlement_id})
    report_id = run_resp.json()["id"]

    response = await client.get(f"/v1/reconciliation/reports/{report_id}/items")
    assert response.status_code == 200
    items = response.json()
    assert len(items) >= 1
    statuses = {item["status"] for item in items}
    assert statuses.issubset({"MATCHED", "AMOUNT_MISMATCH", "MISSING_INTERNAL", "MISSING_IN_PSP"})


@pytest.mark.asyncio
async def test_export_csv(client):
    settlement_id = await _setup_psp_and_settlement(client)
    run_resp = await client.post("/v1/reconciliation/run", json={"settlement_id": settlement_id})
    report_id = run_resp.json()["id"]

    response = await client.get(f"/v1/reconciliation/reports/{report_id}/export")
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    content = response.text
    assert "status" in content
    assert "report_id" in content
