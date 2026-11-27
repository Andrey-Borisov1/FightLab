import asyncio
from app.database.engine import async_session
from app.database.requests import get_fights_without_stats, create_fight_stats
from app.fetcher import fetcher_page
from app.parser import parse_fight_details
from app.convert.convert_stats import parse_ctrl_to_sec, parse_x_of_y
from app.database.models import FightStat, Fighter
from sqlalchemy import text


async def enrich_missing_fight_stats():
    async with async_session() as session:
        await session.execute(
            text("TRUNCATE TABLE fight_stats RESTART IDENTITY CASCADE;")
        )
        fights = await get_fights_without_stats(session=session)
        print(f"Найдено боёв без статистики: {len(fights)}. Начинаем сбор...")

        for fight in fights:
            html = await fetcher_page(fight.url)
            if not html:
                continue

            f1 = await session.get(Fighter, fight.fighter1_id)
            f2 = await session.get(Fighter, fight.fighter2_id)

            rounds_data = parse_fight_details(html)
            if not rounds_data:
                print(f"[-] На странице боя ID {fight.id} нет раундовой таблицы")
                continue

            if isinstance(rounds_data, dict):
                rounds_list = rounds_data.get("rounds", rounds_data.values())
            else:
                rounds_list = rounds_data

            for item in rounds_list:
                if not isinstance(item, dict):
                    continue

                round_num = int(item.get("round", 1))

                # В каждом раунде есть статистика для fighter1 и fighter2
                fighter_pairs = [
                    ("fighter1", f1, fight.fighter1_id),
                    ("fighter2", f2, fight.fighter2_id),
                ]

                for f_key, f_obj, default_id in fighter_pairs:
                    f_data = item.get(f_key)
                    if not f_data or not isinstance(f_data, dict):
                        continue

                    # Определяем ID бойца (по имени или берём дефолтный)
                    target_id = default_id
                    raw_name = f_data.get("name", "").lower()
                    if raw_name:
                        if f1 and f1.name.lower() in raw_name:
                            target_id = f1.id
                        elif f2 and f2.name.lower() in raw_name:
                            target_id = f2.id

                    # Разбираем текстовые показатели в числа
                    sig_l, sig_a = parse_x_of_y(f_data.get("sig_str"))
                    tot_l, tot_a = parse_x_of_y(f_data.get("total_str"))
                    td_l, td_a = parse_x_of_y(f_data.get("td"))
                    ctrl_s = parse_ctrl_to_sec(f_data.get("ctrl"))

                    new_stat = FightStat(
                        fight_id=fight.id,
                        fighter_id=target_id,
                        round_num=round_num,
                        kd=int(f_data.get("kd", 0)),
                        sig_str_landed=sig_l,
                        sig_str_att=sig_a,
                        total_str_landed=tot_l,
                        total_str_att=tot_a,
                        td_landed=td_l,
                        td_att=td_a,
                        sub_att=int(f_data.get("sub_att", 0)),
                        ctrl_sec=ctrl_s,
                    )
                    session.add(new_stat)

            await session.commit()
            print(f"[+] Сохранена статистика для боя ID {fight.id}")
            await asyncio.sleep(1.5)


if __name__ == "__main__":
    asyncio.run(enrich_missing_fight_stats())
