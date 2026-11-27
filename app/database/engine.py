import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.settings import SETTINGS
from app.database.models import Base

# Создаем асинхронный движок
engine = create_async_engine(SETTINGS.DATABASE_URL, echo=True)

# Фабрика асинхронных сессий
async_session = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def init_db():
    print("Создаем таблицы в PostgreSQL (асинхронно)...")
    async with engine.begin() as conn:
        # Стирать старые таблицы пока не будем, создаем только новые
        await conn.run_sync(Base.metadata.create_all)
    print("Все таблицы успешно созданы!")


async def get_db():
    async with async_session() as session:
        yield session


if __name__ == "__main__":
    asyncio.run(init_db())
