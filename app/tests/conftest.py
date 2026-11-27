import pytest
from httpx import AsyncClient, ASGITransport
from app.database.engine import engine
from app.core.main import app
from app.analytics.main import app as analytics_app
from app.settings import SETTINGS


@pytest.fixture  # создаем фикстуру, то что будет до и после тестов
async def client():
    transport = ASGITransport(
        app=app
    )  # берем приложение и подключаем напрямую чтобы робот-браузер сумел кинуть http запрос коду
    async with AsyncClient(
        transport=transport, base_url="http://test"
    ) as ac:  # типо реальный браузер, url просто потому что какой нибудь нужен так это заглушка
        yield ac  # вот тут все тесты
    await engine.dispose()  # все соединения закрывает в пуле


@pytest.fixture
def auth_headers():
    token = SETTINGS.SECRET_KEY.get_secret_value()
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def analytics_client():
    transport = ASGITransport(app=analytics_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    await engine.dispose()
