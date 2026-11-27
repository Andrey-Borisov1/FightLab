from sqlalchemy import select, func, or_
from sqlalchemy.orm import aliased
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import Event, Fighter, Fight, FightStat


async def get_or_create_event(session: AsyncSession, data: dict) -> Event:
    stmt = select(Event).where(Event.url == data["url"])
    result = await session.execute(stmt)
    db_event = result.scalar_one_or_none()
    if db_event is None:
        new_event = Event(
            name=data["name"],
            date=data["date"],
            location=data["location"],
            url=data["url"],
        )
        session.add(new_event)
        await session.flush()  # он открвыает транзакцию но не закрывает о нет но в блоке scraper есть контекстный менеджер который закрывает
        return new_event
    else:
        return db_event


async def get_or_create_fighter(session: AsyncSession, data: dict) -> Fighter:
    stmt = select(Fighter).where(Fighter.url == data["url"])
    result = await session.execute(stmt)
    db_fighter = result.scalar_one_or_none()
    if db_fighter is None:
        new_fighter = Fighter(
            name=data["name"],
            height=data["height"],
            weight=data["weight"],
            reach=data["reach"],
            stance=data["stance"],
            dob=data["dob"],
            url=data["url"],
        )
        session.add(new_fighter)
        await session.flush()
        return new_fighter
    else:
        return db_fighter


async def get_or_create_fight(
    session: AsyncSession,
    data: dict,
    event_id: int,
    fighter1_id: int,
    fighter2_id: int,
    winner_id: (
        int | None
    ),  # указывается несколько параметров так как заполнить некоторые он физически не сможет забирает парссер другое и да то что берется из другой таблицы надо указать
) -> Fight:
    stmt = select(Fight).where(Fight.url == data["fight"])
    result = await session.execute(stmt)
    db_fight = result.scalar_one_or_none()
    if db_fight is None:
        new_fight = Fight(
            event_id=event_id,
            fighter1_id=fighter1_id,
            fighter2_id=fighter2_id,
            winner_id=winner_id,
            url=data["fight"],
            weight_class=data["weight"],
            method=data["ways_to_win"],
            round=data["round"],
            time=data["time"],
        )
        session.add(new_fight)
        await session.flush()
        return new_fight
    else:
        return db_fight


def _parse_of_stat(raw_val: str) -> tuple[int, int]:
    """Превращает '15 of 32' в (15, 32). Если '--' или пусто, возвращает (0, 0)."""
    if not raw_val or "of" not in str(raw_val):
        return 0, 0
    parts = str(raw_val).lower().split("of")
    try:
        return int(parts[0].strip()), int(parts[1].strip())
    except ValueError:
        return 0, 0


def _parse_ctrl_to_sec(raw_ctrl: str) -> int:
    """Превращает время контроля '2:15' в 135 секунд. Если '--' или '0:00', возвращает 0."""
    if not raw_ctrl or ":" not in str(raw_ctrl):
        return 0
    parts = str(raw_ctrl).strip().split(":")
    try:
        return int(parts[0]) * 60 + int(parts[1])
    except ValueError:
        return 0


async def create_fight_stats(
    session: AsyncSession, fight_id: int, fighter_id: int, round_num: int, stats: dict
) -> FightStat:
    stmt = select(FightStat).where(
        FightStat.fight_id == fight_id,
        FightStat.fighter_id == fighter_id,
        FightStat.round_num == round_num,
    )
    result = await session.execute(stmt)
    db_fight_stats = result.scalar_one_or_none()

    if db_fight_stats is None:
        # Безопасно преобразуем строки '0' в числа 0 (если вдруг там будет '--' или пусто, ставим 0)
        kd_val = int(stats["kd"]) if str(stats["kd"]).strip().isdigit() else 0
        sub_val = (
            int(stats["sub_att"]) if str(stats["sub_att"]).strip().isdigit() else 0
        )

        # Разбиваем 'X of Y' на два числа (landed, att)
        sig_landed, sig_att = _parse_of_stat(stats.get("sig_str", ""))
        tot_landed, tot_att = _parse_of_stat(stats.get("total_str", ""))
        td_landed, td_att = _parse_of_stat(stats.get("td", ""))
        ctrl_seconds = _parse_ctrl_to_sec(stats.get("ctrl", ""))

        new_fight_stats = FightStat(
            fight_id=fight_id,
            fighter_id=fighter_id,
            round_num=round_num,
            kd=kd_val,
            sig_str_landed=sig_landed,
            sig_str_att=sig_att,
            total_str_landed=tot_landed,
            total_str_att=tot_att,
            td_landed=td_landed,
            td_att=td_att,
            sub_att=sub_val,
            ctrl_sec=ctrl_seconds,
        )
        session.add(new_fight_stats)
        await session.flush()
        return new_fight_stats
    else:
        return db_fight_stats


async def get_empty_fighters(session: AsyncSession):
    # Выбираем всех бойцов, у которых рос или дата рождения пустые
    stmt = select(Fighter).where((Fighter.height == "") | (Fighter.dob == ""))
    result = await session.execute(stmt)
    return result.scalars().all()


async def update_fighter_details(fighter_id: int, details: dict, session: AsyncSession):
    stmt = select(Fighter).where(Fighter.id == fighter_id)
    result = await session.execute(stmt)
    fighter = result.scalar_one_or_none()
    if fighter and details.get("height"):
        fighter.height = details.get("height", "")
        fighter.weight = details.get("weight", "")
        fighter.reach = details.get("reach", "")
        fighter.stance = details.get("stance", "")
        fighter.dob = details.get("dob", "")
        await session.commit()


async def get_fights_without_stats(session: AsyncSession):
    stmt = (
        select(Fight)
        .outerjoin(FightStat, Fight.id == FightStat.fight_id)
        .where(FightStat.id == None)
    )
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_fighters_from_db(
    db: AsyncSession,
    limit: int = 20,
    offset: int = 0,
    name: str | None = None,
    stance: str | None = None,
    weight: int | None = None,
    reach: float | None = None,
    min_height: float | None = None,
    max_height: float | None = None,
    dob: str | None = None,
):
    stmt = select(Fighter)
    conditions = []

    if name is not None:
        conditions.append(Fighter.name.ilike(f"%{name}%"))
    if stance is not None:
        conditions.append(Fighter.stance.ilike(f"%{stance}%"))
    if weight is not None:
        conditions.append(Fighter.weight.ilike(f"%{weight}%"))
    if reach is not None:
        reach_str = str(int(reach)) if reach.is_integer() else str(reach)
        conditions.append(Fighter.reach.ilike(f"%{reach_str}%"))
    if min_height is not None:
        conditions.append(Fighter.height >= min_height)
    if max_height is not None:
        conditions.append(Fighter.height <= max_height)
    if dob is not None:
        conditions.append(Fighter.dob.ilike(f"%{dob}%"))

    if conditions:
        stmt = stmt.where(*conditions)
    stmt = stmt.offset(offset).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()


async def get_top_strikers_from_db(db: AsyncSession, limit: int = 10):
    stmt = (
        select(
            Fighter.id.label("fighter_id"),  # дает красивое имя
            Fighter.name.label("fighter_name"),
            func.sum(FightStat.sig_str_landed).label("total_sig_str_landed"),
            func.sum(FightStat.kd).label("total_kd"),
            func.count(func.distinct(FightStat.fight_id)).label(
                "total_fights"
            ),  # считает количество строк
        )
        .join(FightStat, Fighter.id == FightStat.fighter_id)
        .group_by(Fighter.id, Fighter.name)  # групируем по имени и айди
        .order_by(func.sum(FightStat.sig_str_landed).desc())  # по убыванию
        .limit(limit)
    )
    result = await db.execute(stmt)
    return result.mappings().all()  # mappings() превращает результат в словари!


async def get_top_grapplers_from_db(db: AsyncSession, limit: int = 10):
    stmt = (
        select(
            Fighter.id.label("fighter_id"),
            Fighter.name.label("fighter_name"),
            func.sum(FightStat.ctrl_sec).label("total_ctrl_sec"),
            func.sum(FightStat.td_landed).label("total_td_landed"),
            func.count(func.distinct(FightStat.fight_id)).label("total_fights"),
        )
        .join(FightStat, Fighter.id == FightStat.fighter_id)
        .group_by(Fighter.id, Fighter.name)
        .order_by(func.sum(FightStat.ctrl_sec).desc())
        .limit(limit)
    )
    result = await db.execute(stmt)
    return result.mappings().all()


async def get_fastest_finishes_from_db(db: AsyncSession, limit: int = 10):
    stmt = (
        select(
            Fight.id.label("fight_id"),
            Fighter.name.label("winner_name"),
            Fight.weight_class,
            Fight.method,
            Fight.round,
            Fight.time,
        )
        .join(Fighter, Fight.winner_id == Fighter.id)
        .where(Fight.round == "1")  # Только 1 раунд
        .where(
            Fight.method.ilike("%KO%") | Fight.method.ilike("%Sub%")
        )  # Досрочные победы
        .order_by(
            Fight.time.asc()
        )  # Сортировка по возрастанию времени (чем меньше, тем быстрее)
        .limit(limit)
    )
    result = await db.execute(stmt)
    return result.mappings().all()


async def get_fighter_fights_history(
    session: AsyncSession, fighter_id: int
) -> list[dict]:
    """Возвращает список всех боев бойца с именами соперников, турнирами и результатом W/L."""
    f1 = aliased(Fighter)
    f2 = aliased(Fighter)

    stmt = (
        select(Fight, Event, f1.name.label("f1_name"), f2.name.label("f2_name"))
        .join(Event, Fight.event_id == Event.id, isouter=True)
        .join(f1, Fight.fighter1_id == f1.id, isouter=True)
        .join(f2, Fight.fighter2_id == f2.id, isouter=True)
        .where(or_(Fight.fighter1_id == fighter_id, Fight.fighter2_id == fighter_id))
        .order_by(Fight.id.desc())
    )
    result = await session.execute(stmt)
    rows = result.all()

    history = []
    for fight, event, f1_name, f2_name in rows:
        # Определяем соперника
        if fight.fighter1_id == fighter_id:
            opponent_id = fight.fighter2_id
            opponent_name = f2_name or "Неизвестный боец"
        else:
            opponent_id = fight.fighter1_id
            opponent_name = f1_name or "Неизвестный боец"

        # Определяем статус (W / L / NC)
        if fight.winner_id is None:
            res_label, res_color = "NC/D", "#757575"
        elif fight.winner_id == fighter_id:
            res_label, res_color = "WIN", "#2e7d32"  # зеленый
        else:
            res_label, res_color = "LOSS", "#c62828"  # красный

        history.append(
            {
                "opponent_id": opponent_id,
                "opponent_name": opponent_name,
                "event_name": event.name if event else "UFC Event",
                "event_date": event.date if event else "-",
                "result_label": res_label,
                "result_color": res_color,
                "fight_id": fight.id,
                "method": getattr(fight, "method", None)
                or "-",  # getattr получить значение объекта с по умолчанию если ошибка
                "round": getattr(fight, "round", None) or "-",
                "time": getattr(fight, "time", None) or "-",
            }
        )

    return history


async def get_event_fights_card(session: AsyncSession, event_id: int) -> list[dict]:
    """Возвращает полный кард боев турнира с именами обоих бойцов и победителем."""
    f1 = aliased(Fighter)
    f2 = aliased(Fighter)

    stmt = (
        select(Fight, f1.name.label("f1_name"), f2.name.label("f2_name"))
        .join(f1, Fight.fighter1_id == f1.id, isouter=True)
        .join(f2, Fight.fighter2_id == f2.id, isouter=True)
        .where(Fight.event_id == event_id)
        .order_by(Fight.id.asc())
    )
    result = await session.execute(stmt)
    rows = result.all()

    fights_card = []
    for fight, f1_name, f2_name in rows:
        fights_card.append(
            {
                "fight_id": fight.id,
                "fighter1_id": fight.fighter1_id,
                "fighter1_name": f1_name or "Неизвестный боец",
                "fighter2_id": fight.fighter2_id,
                "fighter2_name": f2_name or "Неизвестный боец",
                "winner_id": fight.winner_id,
                "weight_class": getattr(fight, "weight_class", None) or "-",
                "method": getattr(fight, "method", None) or "-",
                "round": getattr(fight, "round", None) or "-",
                "time": getattr(fight, "time", None) or "-",
            }
        )
    return fights_card


def _format_sec(seconds: int) -> str:
    if not seconds or seconds <= 0:
        return "0:00"
    mins = seconds // 60
    remainder_seconds = seconds % 60
    return f"{mins}:{remainder_seconds:02d}"  # сам подставит нули


async def get_fight_full_breakdown(session: AsyncSession, fight_id: int):
    fight = await session.get(Fight, fight_id)
    if not fight:
        return None
    event = await session.get(Event, fight.event_id)
    f1 = await session.get(Fighter, fight.fighter1_id)
    f2 = await session.get(Fighter, fight.fighter2_id)
    stmt = (
        select(FightStat)
        .where(FightStat.fight_id == fight_id)
        .order_by(FightStat.round_num.asc())
    )
    result = await session.execute(stmt)
    fight_stats = result.scalars().all()
    rounds_map = {}
    for stat in fight_stats:
        if stat.round_num not in rounds_map:
            rounds_map[stat.round_num] = {}
        if stat.fighter_id == fight.fighter1_id:
            rounds_map[stat.round_num]["f1"] = stat
        elif stat.fighter_id == fight.fighter2_id:
            rounds_map[stat.round_num]["f2"] = stat

    rounds_list = []
    totals = {
        "f1_kd": 0,
        "f2_kd": 0,
        "f1_sig_l": 0,
        "f1_sig_a": 0,
        "f2_sig_l": 0,
        "f2_sig_a": 0,
        "f1_tot_l": 0,
        "f1_tot_a": 0,
        "f2_tot_l": 0,
        "f2_tot_a": 0,
        "f1_td_l": 0,
        "f1_td_a": 0,
        "f2_td_l": 0,
        "f2_td_a": 0,
        "f1_sub": 0,
        "f2_sub": 0,
        "f1_ctrl_sec": 0,
        "f2_ctrl_sec": 0,
        "f1_sig_pct": 0,
        "f2_sig_pct": 0,
    }
    for r_num in sorted(rounds_map.keys()):
        s1 = rounds_map[r_num].get("f1")
        s2 = rounds_map[r_num].get("f2")
        if not s1 or not s2:
            continue
        round_dict = {
            "round_num": r_num,
            "f1_kd": s1.kd,
            "f2_kd": s2.kd,
            "f1_sig_l": s1.sig_str_landed,
            "f1_sig_a": s1.sig_str_att,
            "f2_sig_l": s2.sig_str_landed,
            "f2_sig_a": s2.sig_str_att,
            "f1_tot_l": s1.total_str_landed,
            "f1_tot_a": s1.total_str_att,
            "f2_tot_l": s2.total_str_landed,
            "f2_tot_a": s2.total_str_att,
            "f1_td_l": s1.td_landed,
            "f1_td_a": s1.td_att,
            "f2_td_l": s2.td_landed,
            "f2_td_a": s2.td_att,
            "f1_sub": s1.sub_att,
            "f2_sub": s2.sub_att,
            "f1_ctrl_sec": s1.ctrl_sec,
            "f2_ctrl_sec": s2.ctrl_sec,
            "f1_ctrl_str": _format_sec(s1.ctrl_sec),
            "f2_ctrl_str": _format_sec(s2.ctrl_sec),
        }
        rounds_list.append(round_dict)
        for key, val in round_dict.items():
            if key != "round_num" and isinstance(val, (int, float)):
                totals[key] = totals.get(key, 0) + val
        # Если в totals также нужны отформатированные строки общего времени контроля:
    totals["f1_ctrl_str"] = _format_sec(totals["f1_ctrl_sec"])
    totals["f2_ctrl_str"] = _format_sec(totals["f2_ctrl_sec"])
    if totals["f1_sig_a"] > 0:
        totals["f1_sig_pct"] = round(totals["f1_sig_l"] / totals["f1_sig_a"] * 100)
    if totals["f2_sig_a"] > 0:
        totals["f2_sig_pct"] = round(totals["f2_sig_l"] / totals["f2_sig_a"] * 100)

    chart_labels = ",".join([f"Раунд {r['round_num']}" for r in rounds_list])
    chart_f1_sig = ",".join([str(r["f1_sig_l"]) for r in rounds_list])
    chart_f2_sig = ",".join([str(r["f2_sig_l"]) for r in rounds_list])
    return {
        "fight": fight,
        "event": event,
        "f1": f1,
        "f2": f2,
        "totals": totals,
        "rounds": rounds_list,
        "chart_labels": chart_labels,
        "chart_f1_sig": chart_f1_sig,
        "chart_f2_sig": chart_f2_sig,
    }


async def get_matchup_history(session: AsyncSession, f1_id: int, f2_id: int) -> dict:
    f1_fights = await get_fighter_fights_history(session, f1_id)
    f2_fights = await get_fighter_fights_history(session, f2_id)
    head_to_head = (
        []
    )  # историю всех боёв, проведённых непосредственно между двумя указанными бойцами
    f1_opponents = {}
    for f in f1_fights:
        if f["opponent_id"] != f2_id and f["opponent_id"] not in f1_opponents:
            f1_opponents[f["opponent_id"]] = f
        if f["opponent_id"] == f2_id:
            head_to_head.append(f)

    f2_opponents = {}
    for f in f2_fights:
        if f["opponent_id"] != f1_id and f["opponent_id"] not in f2_opponents:
            f2_opponents[f["opponent_id"]] = f

    common_opponents = (
        []
    )  # содержит сравнение выступлений обоих бойцов против одних и тех же оппонентов.
    for opp_id, f1_fight in f1_opponents.items():
        if opp_id in f2_opponents:
            f2_fight = f2_opponents[opp_id]
            common_opponents.append(
                {
                    "opponent_id": opp_id,
                    "opponent_name": f1_fight["opponent_name"],
                    "f1_fight": f1_fight,
                    "f2_fight": f2_fight,
                }
            )
    return {"head_to_head": head_to_head, "common_opponents": common_opponents}


async def _get_top_fights_by_stat(
    session: AsyncSession, stat_column, limit: int = 10
) -> list[dict]:
    f1 = aliased(Fighter)
    f2 = aliased(Fighter)

    total_val = func.sum(stat_column).label("total_val")
    stmt = (
        select(
            Fight,
            Event.name.label("event_name"),
            f1.name.label("f1_name"),
            f2.name.label("f2_name"),
            total_val,
        )
        .join(Fight, FightStat.fight_id == Fight.id)
        .join(Event, Fight.event_id == Event.id, isouter=True)
        .join(f1, Fight.fighter1_id == f1.id, isouter=True)
        .join(f2, Fight.fighter2_id == f2.id, isouter=True)
        .group_by(Fight.id, Event.name, f1.name, f2.name)
        .having(func.sum(stat_column) > 0)
        .order_by(total_val.desc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    rows = result.all()
    records = []
    for fight, event_name, f1_name, f2_name, val in rows:
        records.append(
            {
                "fight_id": fight.id,
                "f1_id": fight.fighter1_id,
                "f1_name": f1_name or "Неизвестный",
                "f2_id": fight.fighter2_id,
                "f2_name": f2_name or "Неизвестный",
                "winner_id": fight.winner_id,
                "event_name": event_name or "UFC Event",
                "method": fight.method or "—",
                "round": fight.round or "—",
                "value": int(val or 0),
            }
        )
    return records


async def get_fight_records(session: AsyncSession, limit: int = 10) -> dict:
    return {
        "sig_strikes": await _get_top_fights_by_stat(
            session=session, stat_column=FightStat.sig_str_landed, limit=limit
        ),
        "knockdowns": await _get_top_fights_by_stat(
            session=session, stat_column=FightStat.kd, limit=limit
        ),
        "takedowns": await _get_top_fights_by_stat(
            session=session, stat_column=FightStat.td_landed, limit=limit
        ),
    }
