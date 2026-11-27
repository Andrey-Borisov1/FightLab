from fastapi import FastAPI, Depends, HTTPException, Query, Request
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.engine import engine, async_session, get_db
from app.database.models import Event, Fighter, Fight, FightStat
from app.database.requests import (
    get_fighters_from_db,
    get_fastest_finishes_from_db,
    get_top_strikers_from_db,
    get_top_grapplers_from_db,
)
from app.core.schemas import (
    EventSchema,
    FighterSchema,
    FightSchema,
    FightStatSchema,
    FightUpdateSchema,
    FightStatUpdateSchema,
    FightStatCreateSchema,
    TopGrapplerSchema,
    TopStrikerSchema,
    FastestFinishSchema,
)
from app.core.auth import verify_token
from app.core.frontend import router as frontend_router
from fastapi.staticfiles import StaticFiles

app = FastAPI(
    title="FightLab Core Data API",
    description="Центральный сервис FightLab: базы данных бойцов UFC, прошедшие турниры, поединки, детализированная раунд-статистика и гибкие поисковые фильтры.",
    version="1.0.0",
)
app.mount("/static", StaticFiles(directory="app/web/static"), name="static")
app.include_router(frontend_router)


@app.get("/health", tags=["Check"])
async def root():
    return {"message": "Bober Rostislav"}


@app.get("/api/v1/events", response_model=list[EventSchema], tags=["Events"])
async def get_events(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Event).offset(offset).limit(limit)
    result = await db.execute(stmt)
    events = result.scalars().all()
    return events  # благодаря response_model fastapi сам все конвертирует


@app.get("/api/v1/events/{event_id}", response_model=EventSchema, tags=["Events"])
async def get_event_by_id(event_id: int, db: AsyncSession = Depends(get_db)):
    stmt = select(Event).where(Event.id == event_id)
    result = await db.execute(stmt)
    event = result.scalar_one_or_none()
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


@app.get(
    "/api/v1/events/{event_id}/fights",
    response_model=list[FightSchema],
    tags=["Events"],
)
async def get_fights_event(event_id: int, db: AsyncSession = Depends(get_db)):
    stmt = select(Fight).where(Fight.event_id == event_id)
    result = await db.execute(stmt)
    events = result.scalars().all()
    return events


@app.get("/api/v1/fighters", response_model=list[FighterSchema], tags=["Fighters"])
async def get_fighters(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    name: str | None = Query(default=None, description="Поиск по имени"),
    stance: str | None = Query(
        default=None, description="Стойка (Orthodox, Southpaw, Switch)"
    ),
    weight: int | None = Query(default=None, description="Вес в lbs (например, 170)"),
    reach: float | None = Query(
        default=None, description="Размах рук в дюймах (например, 72.0)"
    ),
    min_height: float | None = Query(default=None, description="Минимальный рост"),
    max_height: float | None = Query(default=None, description="Максимальный рост"),
    dob: str | None = Query(
        default=None,
        description="Поиск по дате или году рождения (например, 1987 или Jul)",
    ),
    db: AsyncSession = Depends(get_db),
):
    return await get_fighters_from_db(
        db=db,
        limit=limit,
        offset=offset,
        name=name,
        stance=stance,
        weight=weight,
        reach=reach,
        min_height=min_height,
        max_height=max_height,
        dob=dob,
    )


@app.get(
    "/api/v1/fighters/{fighter_id}", response_model=FighterSchema, tags=["Fighters"]
)
async def get_fighter_by_id(fighter_id: int, db: AsyncSession = Depends(get_db)):
    stmt = select(Fighter).where(Fighter.id == fighter_id)
    result = await db.execute(stmt)
    fighter = result.scalar_one_or_none()
    if fighter is None:
        raise HTTPException(status_code=404, detail="Fighter not found")
    return fighter


@app.get("/api/v1/fights/{fight_id}", response_model=FightSchema, tags=["Fights"])
async def get_fight_by_id(fight_id: int, db: AsyncSession = Depends(get_db)):
    stmt = select(Fight).where(Fight.id == fight_id)
    result = await db.execute(stmt)
    fight = result.scalar_one_or_none()
    if fight is None:
        raise HTTPException(status_code=404, detail="Fight not found")
    return fight


@app.get(
    "/api/v1/fights/{fight_id}/stats",
    response_model=list[FightStatSchema],
    tags=["Fights"],
)
async def get_fight_stat_by_fight_id(
    fight_id: int,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(FightStat).where(FightStat.fight_id == fight_id)
    result = await db.execute(stmt)
    fightStats = result.scalars().all()
    return fightStats


@app.patch("/api/v1/fights/{fight_id}", response_model=FightSchema, tags=["Fights"])
async def patch_fight(
    fight_id: int,
    fight_data: FightUpdateSchema,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_token),
):
    stmt = select(Fight).where(Fight.id == fight_id)
    result = await db.execute(stmt)
    fight = result.scalar_one_or_none()
    if fight is None:
        raise HTTPException(status_code=404, detail="Fight not found")
    updates = fight_data.model_dump(
        exclude_unset=True
    )  # model_dump() превращает схему в обычный словарь, а флаг exclude_unset=True оставляет в нём только те поля, которые клиент реально прислал в JSON
    for field, value in updates.items():
        setattr(
            fight, field, value
        )  # setattr(obj, "name", value), это как obj.name = value
    await db.commit()
    await db.refresh(fight)
    return fight


@app.patch(
    "/api/v1/fight-stats/{stat_id}",
    response_model=FightStatSchema,
    tags=["Fight Stats"],
)
async def patch_fight_stat(
    stat_id: int,
    stat_data: FightStatUpdateSchema,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_token),
):
    stmt = select(FightStat).where(FightStat.id == stat_id)
    result = await db.execute(stmt)
    stat = result.scalar_one_or_none()
    if stat is None:
        raise HTTPException(status_code=404, detail="Fight stat not found")
    updates = stat_data.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(stat, field, value)
    await db.commit()
    await db.refresh(stat)
    return stat


@app.post(
    "/api/v1/fights/{fight_id}/stats",
    response_model=FightStatSchema,
    status_code=201,
    tags=["Fight Stats"],
)
async def post_fight_stat(
    fight_id: int,
    stat_data: FightStatCreateSchema,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_token),
):
    fight = await db.scalar(select(Fight).where(Fight.id == fight_id))
    if fight is None:
        raise HTTPException(status_code=404, detail="Fight not found")
    fighter = await db.scalar(
        select(Fighter).where(Fighter.id == stat_data.fighter_id)
    )  # сразу возвращает первую колонку первой строки
    if fighter is None:
        raise HTTPException(status_code=404, detail="Fighter not found")
    new_stat = FightStat(
        fight_id=fight_id, **stat_data.model_dump()
    )  # превращение в словарь, и распоковка словаря
    db.add(new_stat)  # он синхронный
    await db.commit()
    await db.refresh(new_stat)
    return new_stat


@app.get(
    "/api/v1/fighters/{fighter_id}/fights",
    response_model=list[FightSchema],
    tags=["Fighters"],
)
async def get_fighter_fights(fighter_id: int, db: AsyncSession = Depends(get_db)):
    fighter = await db.scalar(select(Fighter).where(Fighter.id == fighter_id))
    if fighter is None:
        raise HTTPException(status_code=404, detail="Fighter not found")
    stmt = select(Fight).where(
        or_(Fight.fighter1_id == fighter_id, Fight.fighter2_id == fighter_id)
    )
    result = await db.execute(stmt)
    fights = result.scalars().all()
    return fights


@app.get(
    "/api/v1/analytics/top-strikers",
    response_model=list[TopStrikerSchema],
    tags=["Analytics"],
)
async def get_top_strikers(
    limit: int = Query(default=10, ge=1, le=50, description="Количество бойцов в топе"),
    db: AsyncSession = Depends(get_db),
):
    return await get_top_strikers_from_db(db=db, limit=limit)


@app.get(
    "/api/v1/analytics/top-grapplers",
    response_model=list[TopGrapplerSchema],
    tags=["Analytics"],
)
async def get_top_grapplers(
    limit: int = Query(default=10, ge=1, le=50, description="Количество бойцов в топе"),
    db: AsyncSession = Depends(get_db),
):
    return await get_top_grapplers_from_db(db=db, limit=limit)


@app.get(
    "/api/v1/analytics/fastest-finishes",
    response_model=list[FastestFinishSchema],
    tags=["Analytics"],
)
async def get_fastest_finishes(
    limit: int = Query(
        default=10, ge=1, le=50, description="Количество финишей в топе"
    ),
    db: AsyncSession = Depends(get_db),
):
    return await get_fastest_finishes_from_db(db=db, limit=limit)
