from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import Fighter, Fight, FightStat
from sqlalchemy import select, or_


def clamp(value: float) -> int:
    """Ограничивает значение в диапазоне от 0 до 100 и округляет до целого."""
    return max(0, min(100, int(value)))


async def calculate_fighter_rating(session: AsyncSession, fighter_id: int):
    fighter = await session.scalar(select(Fighter).where(Fighter.id == fighter_id))
    if not fighter:
        return None
    stmt_stats = select(FightStat).where(FightStat.fighter_id == fighter_id)
    stats_result = await session.execute(stmt_stats)
    fighter_stats = stats_result.scalars().all()
    stmt_fights = select(Fight).where(
        or_(Fight.fighter1_id == fighter_id, Fight.fighter2_id == fighter_id)
    )
    fights_result = await session.execute(stmt_fights)
    fights = fights_result.scalars().all()
    total_rounds = len(fighter_stats)
    total_fights = len(fights)

    if total_rounds == 0 or total_fights == 0:
        return {
            "fighter_id": fighter.id,
            "fighter_name": fighter.name,
            "striking": 50,
            "grappling": 50,
            "power": 50,
            "defense": 50,
            "stamina": 50,
            "overall": 50,
            "total_fights": total_fights,
        }
    total_sig_landed = sum(s.sig_str_landed for s in fighter_stats)
    total_sig_att = sum(s.sig_str_att for s in fighter_stats)
    total_ctrl_sec = sum(s.ctrl_sec for s in fighter_stats)
    total_td_landed = sum(s.td_landed for s in fighter_stats)
    total_kd = sum(s.kd for s in fighter_stats)

    # Победы нокаутами
    ko_wins = sum(
        1
        for f in fights
        if f.winner_id == fighter_id and f.method and "KO" in f.method.upper()
    )

    # оценка ударки
    avg_sig = total_sig_landed / total_rounds  # ср число ударов
    accuracy = (
        (total_sig_landed / total_sig_att) if total_sig_att > 0 else 0.0
    )  # точность
    striking = clamp(
        (avg_sig / 25) * 50 + accuracy * 50
    )  # 25 ударов за раунд = 50 баллов, точность дает еще до 50 баллов
    # борьба
    avg_ctrl = total_ctrl_sec / total_rounds  # ср контроль
    avg_td = total_td_landed / total_rounds  # ср тк
    grappling = clamp((avg_ctrl / 90) * 60 + (avg_td / 1.5) * 40)
    # оценка мощи
    avg_kd = total_kd / total_fights
    ko_ratio = ko_wins / total_fights
    power = clamp(avg_kd * 50 + ko_ratio * 50)
    stamina = clamp(
        70 + (total_rounds / total_fights) * 6
    )  # чем дольше дерется тем лучше кардио
    defense = clamp(65 + accuracy * 20)
    # итог
    overall = clamp((striking + grappling + power + defense + stamina) / 5)
    return {
        "fighter_id": fighter.id,
        "fighter_name": fighter.name,
        "striking": striking,
        "grappling": grappling,
        "power": power,
        "defense": defense,
        "stamina": stamina,
        "overall": overall,
        "total_fights": total_fights,
    }
