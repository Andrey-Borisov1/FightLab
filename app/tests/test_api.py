async def test_root(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"message": "Bober Rostislav"}


async def test_get_events(client):
    response = await client.get("/api/v1/events")
    assert response.status_code == 200
    assert isinstance(
        response.json(), list
    )  # преврщаем в норм вид из json и проверяем list?


async def test_get_fighters_with_filter(client):
    response = await client.get("/api/v1/fighters?limit=5")
    assert response.status_code == 200
    assert len(response.json()) <= 5


async def test_patch_fight_unauthorized(
    client,
):  # да без заголовка тк проверка на защиту
    response = await client.patch("/api/v1/fights/1", json={"method": "KO/TKO"})
    assert response.status_code == 401


async def test_patch_fight_authorized(client, auth_headers):
    response = await client.patch(
        "/api/v1/fights/1", json={"method": "KO/TKO"}, headers=auth_headers
    )
    assert response.status_code in (200, 404)
