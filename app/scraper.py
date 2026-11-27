import asyncio
from app.fetcher import fetcher_page
from app.parser import (
    parse_events_list,
    parse_event_details,
    parse_fighter_details,
    parse_fight_details,
)
from app.settings import SETTINGS
from app.database.engine import init_db, async_session
from app.database.requests import (
    get_or_create_event,
    get_or_create_fighter,
    get_or_create_fight,
    create_fight_stats,
)


async def save_full_event():
    await init_db()
    print("1. Скачиваем список турниров...")
    # 1. Открываем страницу всех кардов, превращаем в норм словарь пайтон, берем первый
    html = await fetcher_page(SETTINGS.URL, selector="table.b-statistics__table-events")
    events = parse_events_list(html)
    target_event = events  # Берем бой
    async with async_session() as session:
        for target_event in events[85:100]:
            # Сохраняем/получаем кард в БД
            print(f"2. Сохраняем турнир: {target_event['name']}")
            db_event = await get_or_create_event(session, target_event)

            # 2. Открываем страницу определенного карда, превращаем в норм словарь пайтон
            await asyncio.sleep(1.5)
            event_html = await fetcher_page(
                target_event["url"], selector="table.b-fight-details__table"
            )
            fights = parse_event_details(event_html)
            print(
                f"Всего боев в турнире: {len(fights)}. Тестируем сохранение 1-го боя..."
            )
            # 3. Перебираем каждый бой
            print(f"Выбран турнир: {target_event['name']} | {target_event['date']}")
            for fight_data in fights:
                # a) Берем html 1 бойца, превращаем в словарь, и записываем в бд
                await asyncio.sleep(1.5)
                f1_html = await fetcher_page(
                    fight_data["fighter1_url"], selector="ul.b-list__box-list"
                )
                f1_parsed = parse_fighter_details(f1_html)
                f1_parsed["url"] = fight_data[
                    "fighter1_url"
                ]  # собственно ручно дописываем url а то он не знал своего
                if not f1_parsed.get("name"):  # страховка
                    f1_parsed["name"] = fight_data["fighter1_name"]
                f1_db = await get_or_create_fighter(session, f1_parsed)
                # б) Берем html 2 бойца, превращаем в словарь, и записываем в бд
                await asyncio.sleep(1.5)
                f2_html = await fetcher_page(
                    fight_data["fighter2_url"], selector="ul.b-list__box-list"
                )
                f2_parsed = parse_fighter_details(f2_html)
                f2_parsed["url"] = fight_data[
                    "fighter2_url"
                ]  # <- ВАЖНО: привязываем URL!
                if not f2_parsed.get("name"):
                    f2_parsed["name"] = fight_data["fighter2_name"]
                f2_db = await get_or_create_fighter(session, f2_parsed)
                # в) Берем html боя, превращаем в словарь, и записываем в бд
                await asyncio.sleep(1.5)
                fight_html = await fetcher_page(
                    fight_data["fight"], selector="table.b-fight-details__table"
                )
                fight_parsed = parse_fight_details(fight_html)
                print(
                    f"DEBUG: Найдено раундов в бою: {len(fight_parsed.get('rounds', []))}"
                )

                # Вычисляем winner_id
                winner_name = (
                    fight_parsed["winner"].strip() if fight_parsed["winner"] else ""
                )

                if winner_name == f1_db.name.strip():
                    winner_id = f1_db.id
                elif winner_name == f2_db.name.strip():
                    winner_id = f2_db.id
                else:
                    winner_id = None

                fight_db = await get_or_create_fight(
                    session=session,
                    data=fight_data,
                    event_id=db_event.id,
                    fighter1_id=f1_db.id,
                    fighter2_id=f2_db.id,
                    winner_id=winner_id,
                )
                # г) Записываем детальную статичтику боя для бойца 1 и 2
                # fight_parsed["rounds"] — это список раундов из parse_fight_details
                print(f"Сохраняем раунды (найдено: {len(fight_parsed['rounds'])})...")
                for round_info in fight_parsed["rounds"]:
                    r1 = round_info["fighter1"]
                    r2 = round_info["fighter2"]

                    # Определяем, чья статистика лежит в fighter1, а чья в fighter2
                    if r1["name"].strip() == f1_db.name.strip():
                        f1_stats, f2_stats = r1, r2
                    else:
                        f1_stats, f2_stats = r2, r1

                    # Статистика первого бойца
                    await create_fight_stats(
                        session=session,
                        fight_id=fight_db.id,
                        fighter_id=f1_db.id,
                        round_num=round_info["round"],
                        stats=f1_stats,
                    )
                    # Статистика второго бойца
                    await create_fight_stats(
                        session=session,
                        fight_id=fight_db.id,
                        fighter_id=f2_db.id,
                        round_num=round_info["round"],
                        stats=f2_stats,
                    )
                print("3. Фиксируем транзакцию (commit)...")
                await session.commit()
            print("ГОТОВО! Данные первого боя успешно в базе.")


if __name__ == "__main__":
    asyncio.run(save_full_event())
