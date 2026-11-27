from app.database.engine import async_session
from sqlalchemy import select, text
from app.database.models import FightStat
import asyncio


def parse_x_of_y(stat_str: str | None) -> tuple[int, int]:
    if not stat_str or " of " not in stat_str:
        return (0, 0)
    parts = stat_str.split(" of ")
    try:
        return (int(parts[0].strip()), int(parts[1].strip()))
    except (ValueError, IndexError):
        return (0, 0)


def parse_ctrl_to_sec(ctrl_str: str | None) -> int:
    if not ctrl_str or ":" not in ctrl_str:
        return 0
    parts = ctrl_str.split(":")
    try:
        return int(parts[0].strip()) * 60 + int(parts[1].strip())
    except (ValueError, IndexError):
        return 0


async def convert_all_stats():
    async with async_session() as session:
        await session.execute(text("""
    ALTER TABLE fight_stats 
    ADD COLUMN IF NOT EXISTS sig_str_landed INTEGER DEFAULT 0,
    ADD COLUMN IF NOT EXISTS sig_str_att INTEGER DEFAULT 0,
    ADD COLUMN IF NOT EXISTS total_str_landed INTEGER DEFAULT 0,
    ADD COLUMN IF NOT EXISTS total_str_att INTEGER DEFAULT 0,
    ADD COLUMN IF NOT EXISTS td_landed INTEGER DEFAULT 0,
    ADD COLUMN IF NOT EXISTS td_att INTEGER DEFAULT 0,
    ADD COLUMN IF NOT EXISTS ctrl_sec INTEGER DEFAULT 0;
"""))
        stmt = select(FightStat)
        result = await session.execute(stmt)
        stats = result.scalars().all()
        for stat in stats:
            sig_l, sig_a = parse_x_of_y(stat.sig_str)
            tot_l, tot_a = parse_x_of_y(stat.total_str)
            td_l, td_a = parse_x_of_y(stat.td)
            ctrl_s = parse_ctrl_to_sec(stat.ctrl)

            new_stat = FightStat(
                fight_id=stat.fight_id,
                fighter_id=stat.fighter_id,
                round_num=stat.round_num,
                kd=stat.kd,
                sig_str_landed=stat.sig_l,
                sig_str_att=stat.sig_a,
                total_str_landed=stat.tot_l,
                total_str_att=stat.tot_a,
                td_landed=stat.td_l,
                td_att=stat.td_a,
                sub_att=stat.sub_att,
                ctrl_sec=stat.ctrl_s,
            )

        await session.commit()
        await session.execute(text("""
    ALTER TABLE fight_stats 
    DROP COLUMN IF EXISTS sig_str,
    DROP COLUMN IF EXISTS total_str,
    DROP COLUMN IF EXISTS td,
    DROP COLUMN IF EXISTS ctrl;
"""))
        await session.commit()


if __name__ == "__main__":
    asyncio.run(convert_all_stats())
