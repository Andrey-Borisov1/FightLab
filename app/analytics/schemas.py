from pydantic import BaseModel, Field


class FighterRatingSchema(BaseModel):
    fighter_id: int = Field(description="Уникальный ID бойца", examples=[13])
    fighter_name: str = Field(
        description="Имя и фамилия бойца", examples=["Conor McGregor"]
    )
    striking: int = Field(
        ge=0,
        le=100,
        description="Точность акцентированных ударов (landed / att) + общий объём донесённых ударов за раунд.",
        examples=[100],
    )
    grappling: int = Field(
        ge=0,
        le=100,
        description="Успешность тейкдаунов (td_landed) + время контроля в секундах (ctrl_sec).",
        examples=[100],
    )
    power: int = Field(
        ge=0,
        le=100,
        description="Нокдауны (kd) + процент побед нокаутами (KO/TKO).",
        examples=[100],
    )
    defense: int = Field(
        ge=0,
        le=100,
        description="Низкое количество пропущенных акцентированных ударов от оппонентов + защита от тейкдаунов.",
        examples=[100],
    )
    stamina: int = Field(
        ge=0,
        le=100,
        description="Сохранение объема ударов/контроля к 3-му и 5-му раундам относительно 1-го раунда.",
        examples=[100],
    )
    overall: int = Field(
        ge=0,
        le=100,
        description="Средневзвешенная сумма всех 5 характеристик.",
        examples=[67],
    )
    total_fights: int = Field(
        description="количество боёв, на основе которых посчитан рейтинг",
        examples=[19],
    )


class MatchupPredictionResponse(BaseModel):
    fighter1_id: int = Field(
        description="ID бойца 1",
        examples=[1],
    )
    fighter2_id: int = Field(
        description="ID бойца 2",
        examples=[1],
    )
    fighter1_name: str = Field(
        description="Имя бойца 1",
        examples=["Conor McGregor"],
    )
    fighter2_name: str = Field(
        description="Имя бойца 1",
        examples=["Ilia Topuria"],
    )

    # Шансы на победу (от 0.0 до 1.0)
    fighter1_win_prob: float = Field(
        ge=0,
        le=100,
        description="Шансы на победу в процентах бойца 1",
        examples=[50.0],
    )
    fighter2_win_prob: float = Field(
        ge=0,
        le=100,
        description="Шансы  на победу в процентах бойца 2",
        examples=[50.0],
    )

    predicted_method: str = Field(
        description="Метод победы: KO/TKO, Submission или Decision",
        examples=["KO/TKO"],
    )

    # Список ключевых факторов (почему такой прогноз)
    key_factors: list[str] = Field(
        default_factory=list,
        description="Факторы почему у одного бойца выше вероятность победы над другим",
        examples=[
            "Conor McGregor значительно превосходит оппонента в ударной технике."
        ],
    )
    excitement_score: int = Field(
        description="Оценка боя на зрелищность",
        examples=[10],
    )
