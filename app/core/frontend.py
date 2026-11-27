from fastapi import Depends, HTTPException, Query, Request, APIRouter
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from fastapi.templating import Jinja2Templates

from app.database.engine import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.requests import (
    get_fighters_from_db,
    get_fastest_finishes_from_db,
    get_top_strikers_from_db,
    get_top_grapplers_from_db,
    get_fighter_fights_history,
    get_event_fights_card,
    get_matchup_history,
    get_fight_records,
)
from app.database.models import Event, Fighter
from app.analytics.scoring import calculate_fighter_rating
from app.analytics.predictor import predict_matchup
from app.database.requests import get_fight_full_breakdown

router = APIRouter(tags=["Web UI"])
templates = Jinja2Templates(directory="app/web/templates")


@router.get("/", response_class=HTMLResponse, tags=["Web UI"])
async def web_index(
    request: Request,
    name: str | None = Query(default=None),
    stance: str | None = Query(default=None),
    weight: str | None = Query(default=None),
    reach: str | None = Query(default=None),
    min_height: str | None = Query(default=None),
    max_height: str | None = Query(default=None),
    dob: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db),
):
    clean_name = name.strip() if name and name.strip() else None
    clean_stance = stance.strip() if stance and stance.strip() else None
    clean_dob = dob.strip() if dob and dob.strip() else None

    clean_weight = int(weight) if weight and weight.strip().isdigit() else None
    clean_reach = float(reach) if reach and reach.strip() else None
    clean_min_h = float(min_height) if min_height and min_height.strip() else None
    clean_max_h = float(max_height) if max_height and max_height.strip() else None
    fighters = await get_fighters_from_db(
        session,
        limit=50,
        name=clean_name,
        stance=clean_stance,
        weight=clean_weight,
        reach=clean_reach,
        min_height=clean_min_h,
        max_height=clean_max_h,
        dob=clean_dob,
    )
    # Проверяем, включен ли хотя бы один дополнительный фильтр, чтобы держать шторку открытой
    has_advanced = any(
        [clean_stance, clean_weight, clean_reach, clean_min_h, clean_max_h, clean_dob]
    )

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "fighters": fighters,
            "search_name": clean_name or "",
            "selected_stance": clean_stance or "",
            "weight": clean_weight or "",
            "reach": clean_reach or "",
            "min_height": clean_min_h or "",
            "max_height": clean_max_h or "",
            "dob": clean_dob or "",
            "has_advanced": has_advanced,
        },
    )


@router.get("/fighter/{fighter_id}", response_class=HTMLResponse, tags=["Web UI"])
async def web_fighter_profile(
    fighter_id: int, request: Request, session: AsyncSession = Depends(get_db)
):
    fighter = await session.get(Fighter, fighter_id)
    if not fighter:
        raise HTTPException(status_code=404, detail="Fighter not found")

    # Рассчитываем 0-100 рейтинги бойца
    rating = await calculate_fighter_rating(session, fighter_id)

    # Историю боев подтягиваем
    fights_history = await get_fighter_fights_history(session, fighter_id)

    return templates.TemplateResponse(
        request=request,
        name="fighter.html",
        context={"fighter": fighter, "rating": rating, "fights": fights_history},
    )


@router.get("/predict-page", response_class=HTMLResponse, tags=["Web UI"])
async def web_predict_page(
    request: Request,
    f1_id: int | None = Query(None),
    f2_id: int | None = Query(None),
    session: AsyncSession = Depends(get_db),
):
    matchup_history = None
    f1_rating = None
    f2_rating = None
    f1_obj = None
    f2_obj = None
    # Загружаем всех бойцов для выпадения в выпадающем списке
    fighters = await get_fighters_from_db(session, limit=200)

    prediction = None
    error = None

    if f1_id and f2_id:
        if f1_id == f2_id:
            error = "Выберите двух разных бойцов для прогноза!"
        else:
            f1_rating = await calculate_fighter_rating(session, f1_id)
            f2_rating = await calculate_fighter_rating(session, f2_id)
            f1_obj = await session.get(Fighter, f1_id)
            f2_obj = await session.get(Fighter, f2_id)
            prediction = await predict_matchup(session, f1_id, f2_id)
            matchup_history = await get_matchup_history(session, f1_id, f2_id)
            if not prediction:
                error = "Не удалось рассчитать прогноз для выбранных бойцов."

    return templates.TemplateResponse(
        request=request,
        name="predict.html",
        context={
            "fighters": fighters,
            "prediction": prediction,
            "error": error,
            "f1_id": f1_id,
            "f2_id": f2_id,
            "f1_rating": f1_rating,
            "f2_rating": f2_rating,
            "f1_obj": f1_obj,
            "f2_obj": f2_obj,
            "matchup_history": matchup_history,
        },
    )


@router.get("/leaderboards", response_class=HTMLResponse, tags=["Web UI"])
async def web_leaderboards(request: Request, session: AsyncSession = Depends(get_db)):
    strikers = await get_top_strikers_from_db(db=session, limit=10)
    grapplers = await get_top_grapplers_from_db(db=session, limit=10)
    finishes = await get_fastest_finishes_from_db(db=session, limit=10)

    return templates.TemplateResponse(
        request=request,
        name="leaderboards.html",
        context={
            "strikers": strikers,
            "grapplers": grapplers,
            "finishes": finishes,
        },
    )


@router.get("/events", response_class=HTMLResponse, tags=["Web UI"])
async def web_events_list(request: Request, session: AsyncSession = Depends(get_db)):
    stmt = select(Event).order_by(Event.id.desc())
    result = await session.execute(stmt)
    events = result.scalars().all()
    return templates.TemplateResponse(
        request=request,
        name="events.html",
        context={"events": events},
    )


@router.get("/event/{event_id}", response_class=HTMLResponse, tags=["Web UI"])
async def web_event_detail(
    event_id: int, request: Request, session: AsyncSession = Depends(get_db)
):
    event = await session.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    fights = await get_event_fights_card(session, event_id)
    return templates.TemplateResponse(
        request=request,
        name="event_detail.html",
        context={"event": event, "fights": fights},
    )


@router.get("/fight/{fight_id}", response_class=HTMLResponse, tags=["Web UI"])
async def web_fight_detail(
    request: Request, fight_id: int, session: AsyncSession = Depends(get_db)
):
    data = await get_fight_full_breakdown(session, fight_id)
    if not data:
        raise HTTPException(status_code=404, detail="Бой не найден")
    return templates.TemplateResponse(
        request=request,
        name="fight_detail.html",
        context={"request": request, **data},
    )


@router.get("/records", response_class=HTMLResponse, tags=["Web UI"])
async def web_records(request: Request, session: AsyncSession = Depends(get_db)):
    records = await get_fight_records(session, limit=10)
    return templates.TemplateResponse(
        request=request,
        name="records.html",
        context={"request": request, **records},
    )
