import pytest


async def test_root(analytics_client):
    response = await analytics_client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Bober Rostislav"}


async def test_get_fighter_rating(analytics_client):
    # Проверяем получение рейтинга бойца с ID = 1
    response = await analytics_client.get("/api/v1/ratings/fighter/1")
    assert response.status_code == 200

    data = response.json()
    assert data["fighter_id"] == 1
    assert "overall" in data
    assert 0 <= data["overall"] <= 100
    assert 0 <= data["striking"] <= 100


async def test_get_fighter_rating_not_found(analytics_client):
    # Проверяем 404 для несуществующего бойца
    response = await analytics_client.get("/api/v1/ratings/fighter/999999")
    assert response.status_code == 404


async def test_matchup_predictor(analytics_client):
    # Проверяем предсказание боя между бойцами 1 и 2
    response = await analytics_client.get("/api/v1/predict/matchup?f1_id=1&f2_id=2")
    assert response.status_code == 200

    data = response.json()
    assert data["fighter1_id"] == 1
    assert data["fighter2_id"] == 2

    # Проверяем, что сумма вероятностей равна 100%
    total_prob = round(data["fighter1_win_prob"] + data["fighter2_win_prob"], 1)
    assert total_prob == 100.0

    assert isinstance(data["key_factors"], list)
    assert 1 <= data["excitement_score"] <= 10


async def test_matchup_same_fighter(analytics_client):
    # Проверяем, что бой бойца против самого себя возвращает 400 Bad Request
    response = await analytics_client.get("/api/v1/predict/matchup?f1_id=1&f2_id=1")
    assert response.status_code == 400
    assert (
        response.json()["detail"] == "Cannot predict matchup between the same fighter"
    )
