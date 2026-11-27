from fastapi import FastAPI, Depends, HTTPException, Query
from app.database.engine import get_db
from app.analytics.schemas import FighterRatingSchema, MatchupPredictionResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.analytics.scoring import calculate_fighter_rating
from app.analytics.predictor import predict_matchup

app = FastAPI(
    title="FightLab Analytics & Prediction API",
    description="Интеллектуальный сервис FightLab: генерация 0-100 радарных характеристик бойцов, матчап-предиктор исходов боев, ключевые факторы и оценка зрелищности (Excitement Score).",
    version="1.0.0",
)


@app.get("/", tags=["Check"])
async def root():
    return {"message": "Bober Rostislav"}


@app.get("/api/v1/ratings/fighter/{fighter_id}", response_model=FighterRatingSchema)
async def get_mark_fighter(
    fighter_id: int,
    session: AsyncSession = Depends(get_db),
):
    result = await calculate_fighter_rating(session=session, fighter_id=fighter_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Fighter not found")
    return result


@app.get("/api/v1/predict/matchup", response_model=MatchupPredictionResponse)
async def get_matchup_prediction(
    f1_id: int = Query(description="ID первого бойца"),
    f2_id: int = Query(description="ID второго бойца"),
    session: AsyncSession = Depends(get_db),
):
    # Проверка на одинаковых бойцов
    if f1_id == f2_id:
        raise HTTPException(
            status_code=400, detail="Cannot predict matchup between the same fighter"
        )
    prediction = await predict_matchup(session, f1_id, f2_id)
    if not prediction:
        raise HTTPException(status_code=404, detail="One or both fighters not found")
    return prediction
