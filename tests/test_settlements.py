import base64
import pytest


async def _create_stripe_psp(client):
    response = await client.post("/v1/psps", json={"name": "Stripe", "slug": "stripe"})
    return response.json()


@pytest.mark.asyncio
async def test_ingest_settlement_json(client):
    await _create_stripe_psp(client)
    payload = {
        "psp_slug": "stripe",
        "period_start": "2024-01-01",
        "period_end": "2024-01-31",
        "json_data": [
            {
                "id": "txn_001",
                "amount": 1000,
                "currency": "usd",
                "type": "charge",
                "fee": 30,
                "net": 970,
                "created": 1704067200,
            }
        ],
    }
    response = await client.post("/v1/settlements/ingest", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "COMPLETED"
    assert data["period_start"] == "2024-01-01"


@pytest.mark.asyncio
async def test_ingest_settlement_csv(client):
    await _create_stripe_psp(client)
    csv_content = "id,amount,currency,type,fee,net\ntxn_csv_001,2000,usd,charge,60,1940\n"
    csv_b64 = base64.b64encode(csv_content.encode()).decode()
    payload = {
        "psp_slug": "stripe",
        "period_start": "2024-02-01",
        "period_end": "2024-02-28",
        "csv_data": csv_b64,
    }
    response = await client.post("/v1/settlements/ingest", json=payload)
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_ingest_no_data(client):
    await _create_stripe_psp(client)
    payload = {
        "psp_slug": "stripe",
        "period_start": "2024-03-01",
        "period_end": "2024-03-31",
    }
    response = await client.post("/v1/settlements/ingest", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_ingest_unknown_psp(client):
    payload = {
        "psp_slug": "unknown-psp",
        "period_start": "2024-01-01",
        "period_end": "2024-01-31",
        "json_data": [],
    }
    response = await client.post("/v1/settlements/ingest", json=payload)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_list_settlements(client):
    await _create_stripe_psp(client)
    await client.post(
        "/v1/settlements/ingest",
        json={
            "psp_slug": "stripe",
            "period_start": "2024-04-01",
            "period_end": "2024-04-30",
            "json_data": [{"id": "txn_list", "amount": 500, "currency": "usd", "type": "charge"}],
        },
    )
    response = await client.get("/v1/settlements")
    assert response.status_code == 200
    assert len(response.json()) >= 1


@pytest.mark.asyncio
async def test_get_settlement_not_found(client):
    response = await client.get("/v1/settlements/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_settlement_items(client):
    await _create_stripe_psp(client)
    ingest_resp = await client.post(
        "/v1/settlements/ingest",
        json={
            "psp_slug": "stripe",
            "period_start": "2024-05-01",
            "period_end": "2024-05-31",
            "json_data": [
                {"id": "txn_item_001", "amount": 1500, "currency": "usd", "type": "charge"},
                {"id": "txn_item_002", "amount": 500, "currency": "usd", "type": "refund"},
            ],
        },
    )
    settlement_id = ingest_resp.json()["id"]
    response = await client.get(f"/v1/settlements/{settlement_id}/items")
    assert response.status_code == 200
    items = response.json()
    assert len(items) == 2
    txn_ids = {item["external_transaction_id"] for item in items}
    assert txn_ids == {"txn_item_001", "txn_item_002"}
