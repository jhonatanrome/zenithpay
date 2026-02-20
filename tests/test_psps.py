import pytest


@pytest.mark.asyncio
async def test_create_psp(client):
    response = await client.post("/v1/psps", json={"name": "Stripe", "slug": "stripe"})
    assert response.status_code == 201
    data = response.json()
    assert data["slug"] == "stripe"
    assert data["name"] == "Stripe"
    assert "id" in data


@pytest.mark.asyncio
async def test_create_psp_duplicate_slug(client):
    await client.post("/v1/psps", json={"name": "Stripe", "slug": "stripe-dup"})
    response = await client.post("/v1/psps", json={"name": "Stripe 2", "slug": "stripe-dup"})
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_list_psps(client):
    await client.post("/v1/psps", json={"name": "Stripe", "slug": "stripe-list"})
    response = await client.get("/v1/psps")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    slugs = [p["slug"] for p in response.json()]
    assert "stripe-list" in slugs


@pytest.mark.asyncio
async def test_create_psp_with_config(client):
    config = {"api_key": "sk_test_xxx", "webhook_secret": "whsec_yyy"}
    response = await client.post("/v1/psps", json={"name": "Stripe Config", "slug": "stripe-cfg", "config": config})
    assert response.status_code == 201
    assert response.json()["config"] == config
