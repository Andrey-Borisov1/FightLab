import asyncio
import re
from sqlalchemy import select, text
from app.database.engine import async_session
from app.database.models import Fighter


def parse_height_to_cm(height_str: str | None) -> float | None:
    if height_str is None or height_str == "--":
        return None
    match = re.search(
        r"(\d+)'\s*(\d+)?", height_str
    )  # одна или больше цифр подряд, 1 символ ', ищет любые пробелы, ищет цифры но они необязательны ?
    if not match:
        return None

    feet = int(match.group(1))  # только (\d+)
    inches = int(match.group(2)) if match.group(2) else 0  # только (\d+)?

    total_inches = feet * 12 + inches
    cm = round(total_inches * 2.54, 1)  # Например 177.8
    return cm


async def convert_all_heights():
    async with async_session() as session:
        # 1. Получаем всех бойцов
        stmt = select(Fighter)
        result = await session.execute(stmt)
        fighters = result.scalars().all()
        updated_count = 0
        for fighter in fighters:
            # Если рост всё ещё строка с кавычкой
            if isinstance(fighter.height, str) and "'" in fighter.height:
                cm_value = parse_height_to_cm(fighter.height)
                # Сохраняем пока как строку с числом, чтобы не было конфликта типов
                fighter.height = str(cm_value) if cm_value is not None else None
                updated_count += 1

        await session.commit()
        print(f"Конвертировано {updated_count} записей о росте.")

        # 2. Меняем тип колонки height в PostgreSQL со String на FLOAT
        print("Изменяем тип столбца 'height' в PostgreSQL на FLOAT...")
        alter_query = text(
            "ALTER TABLE fighters ALTER COLUMN height TYPE FLOAT USING height::double precision;"
        )  # выбираем изменение структуры таблицы, измменение определенной колонки, изменение типа данных, старые значение переведи в float
        await session.execute(alter_query)
        await session.commit()
        print("Тип столбца успешно изменён на FLOAT!")


if __name__ == "__main__":
    asyncio.run(convert_all_heights())
