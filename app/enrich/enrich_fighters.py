from app.database.requests import get_empty_fighters, update_fighter_details
from app.database.engine import async_session
from app.fetcher import fetcher_page
from app.parser import parse_fighter_details
import asyncio


async def enrich_empry_fighters():
    async with async_session() as session:
        empty_fighters = await get_empty_fighters(session=session)
        print(
            f"Найдено {len(empty_fighters)} бойцов с пустыми данными. Начинаем обогащение...."
        )
        for fighter in empty_fighters:
            html = await fetcher_page(fighter.url, selector="ul.b-list__box-list")
            details = parse_fighter_details(html)
            await update_fighter_details(
                fighter_id=fighter.id, details=details, session=session
            )
            print(f"[+] Обновлен боец: {fighter.name}")
            await asyncio.sleep(1.5)




if __name__ == "__main__":
    asyncio.run(enrich_empry_fighters())
