import pytest


@pytest.mark.asyncio
async def test_create_transaction(client):
    payload = {
        "transaction_id": "txn_int_001",
        "amount": "9.70",
        "currency": "USD",
        "type": "charge",
    }
    response = await client.post("/v1/transactions", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["transaction_id"] == "txn_int_001"
    assert data["status"] == "COMPLETED"


@pytest.mark.asyncio
async def test_create_transaction_duplicate(client):
    payload = {"transaction_id": "txn_dup", "amount": "5.00", "currency": "USD", "type": "charge"}
    await client.post("/v1/transactions", json=payload)
    response = await client.post("/v1/transactions", json=payload)
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_list_transactions(client):
    await client.post(
        "/v1/transactions",
        json={"transaction_id": "txn_list_001", "amount": "10.00", "currency": "USD", "type": "charge"},
    )
    response = await client.get("/v1/transactions")
    assert response.status_code == 200
    txn_ids = [t["transaction_id"] for t in response.json()]
    assert "txn_list_001" in txn_ids
