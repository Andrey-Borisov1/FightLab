from pydantic import BaseModel, ConfigDict, Field, field_serializer
from typing import Optional
from datetime import datetime


class EventSchema(BaseModel):
    id: int = Field(description="Уникальный ID турнира", examples=[1])
    name: str = Field(
        description="Название турнира UFC",
        examples=["UFC 300: Pereira vs. Hill"],
    )
    date: str = Field(
        description="Дата проведения турнира", examples=["April 13, 2024"]
    )
    location: str = Field(
        description="Место проведения", examples=["Las Vegas, Nevada, USA"]
    )
    url: str = Field(
        description="Ссылка на турнир на ufcstats.com",
        examples=["http://ufcstats.com/event-details/12345"],
    )
    created_at: datetime = Field(
        description="Дата и время создания записи",
        examples=["2010-08-31 03:00:00"],
    )
    updated_at: datetime = Field(
        description="Дата и время последнего обновления",
        examples=["2010-08-31 03:00:00"],
    )

    model_config = ConfigDict(from_attributes=True)

    @field_serializer("created_at", "updated_at")
    def serialize_dt(self, dt: datetime) -> str:
        # Превращаем в чистую строку вида "2026-11-04 09:24:48"
        return dt.strftime("%Y-%m-%d %H:%M:%S")


class FighterSchema(BaseModel):
    id: int = Field(description="Уникальный ID бойца", examples=[10])
    name: str = Field(description="Имя и фамилия бойца", examples=["Jon Jones"])
    height: float | None = Field(
        default=None, description="Рост бойца в сантиметрах", examples=[193.0]
    )
    weight: str | None = Field(
        default=None, description="Вес бойца", examples=["248 lbs."]
    )
    reach: str | None = Field(
        default=None, description="Размах рук в дюймах", examples=['84.0"']
    )
    stance: str | None = Field(
        default=None,
        description="Стойка (Orthodox, Southpaw, Switch)",
        examples=["Orthodox"],
    )
    dob: str | None = Field(
        default=None, description="Дата рождения", examples=["Jul 19, 1987"]
    )
    url: str = Field(
        description="Ссылка на профиль бойца на ufcstats.com",
        examples=["http://ufcstats.com/fighter-details/12345"],
    )
    created_at: datetime = Field(
        description="Дата и время создания записи",
        examples=["2010-08-31 03:00:00"],
    )
    updated_at: datetime = Field(
        description="Дата и время последнего обновления",
        examples=["2010-08-31 03:00:00"],
    )
    model_config = ConfigDict(from_attributes=True)

    @field_serializer("created_at", "updated_at")
    def serialize_dt(self, dt: datetime) -> str:
        # Превращаем в чистую строку вида "2026-11-04 09:24:48"
        return dt.strftime("%Y-%m-%d %H:%M:%S")


class FightSchema(BaseModel):
    id: int = Field(description="Уникальный ID боя", examples=[100])
    event_id: int = Field(
        description="ID турнира, на котором состоялся бой", examples=[1]
    )
    fighter1_id: int = Field(
        description="ID первого бойца (красный угол)", examples=[10]
    )
    fighter2_id: int = Field(description="ID второго бойца (синий угол)", examples=[20])
    winner_id: int | None = Field(
        default=None,
        description="ID победителя (None при ничьей или No Contest)",
        examples=[10],
    )
    weight_class: str = Field(description="Весовая категория", examples=["Heavyweight"])
    method: str = Field(
        description="Способ победы (KO/TKO, Submission, Decision)",
        examples=["KO/TKO"],
    )
    round: str = Field(description="Раунд завершения боя", examples=["1"])
    time: str = Field(description="Время остановки боя в раунде", examples=["4:17"])
    url: str = Field(
        description="Ссылка на детали боя на ufcstats.com",
        examples=["http://ufcstats.com/fight-details/12345"],
    )
    created_at: datetime = Field(
        description="Дата и время создания записи",
        examples=["2010-08-31 03:00:00"],
    )
    updated_at: datetime = Field(
        description="Дата и время последнего обновления",
        examples=["2010-08-31 03:00:00"],
    )
    model_config = ConfigDict(from_attributes=True)

    @field_serializer("created_at", "updated_at")
    def serialize_dt(self, dt: datetime) -> str:
        # Превращаем в чистую строку вида "2026-11-04 09:24:48"
        return dt.strftime("%Y-%m-%d %H:%M:%S")


class FightStatSchema(BaseModel):
    id: int = Field(description="ID записи статистики", examples=[1])
    fight_id: int = Field(description="ID боя", examples=[100])
    fighter_id: int = Field(description="ID бойца", examples=[10])
    round_num: int = Field(description="Номер раунда", examples=[1])
    kd: int = Field(description="Нокдауны", examples=[0])
    sig_str_landed: int = Field(
        description="Акцентированные удары (попал)", examples=[24]
    )
    sig_str_att: int = Field(
        description="Акцентированные удары (выбросил)", examples=[47]
    )
    total_str_landed: int = Field(description="Всего ударов (попал)", examples=[25])
    total_str_att: int = Field(description="Всего ударов (выбросил)", examples=[48])
    td_landed: int = Field(description="Тейкдауны (успешно)", examples=[0])
    td_att: int = Field(description="Тейкдауны (попыток)", examples=[1])
    sub_att: int = Field(description="Попытки сабмишенов", examples=[0])
    ctrl_sec: int = Field(description="Время контроля в секундах", examples=[18])
    created_at: datetime = Field(
        description="Дата и время создания записи",
        examples=["2010-08-31 03:00:00"],
    )
    updated_at: datetime = Field(
        description="Дата и время последнего обновления",
        examples=["2010-08-31 03:00:00"],
    )

    model_config = ConfigDict(from_attributes=True)

    @field_serializer("created_at", "updated_at")
    def serialize_dt(self, dt: datetime) -> str:
        return dt.strftime("%Y-%m-%d %H:%M:%S")


class FightUpdateSchema(BaseModel):
    winner_id: int | None = Field(
        default=None, description="Новый ID победителя", examples=[10]
    )
    weight_class: str | None = Field(
        default=None, description="Весовая категория", examples=["Lightweight"]
    )
    method: str | None = Field(
        default=None,
        description="Способ победы",
        examples=["Decision - Unanimous"],
    )
    round: str | None = Field(
        default=None, description="Раунд завершения", examples=["3"]
    )
    time: str | None = Field(
        default=None, description="Время раунда", examples=["5:00"]
    )


class FightStatUpdateSchema(BaseModel):
    round_num: int | None = Field(
        default=None, description="Номер раунда", examples=[2]
    )
    kd: int | None = Field(
        default=None, description="Количество нокдаунов", examples=[0]
    )
    sig_str: str | None = Field(
        default=None, description="Акцентированные удары", examples=["15 of 30"]
    )
    total_str: str | None = Field(
        default=None, description="Всего ударов", examples=["20 of 35"]
    )
    td: str | None = Field(default=None, description="Тейкдауны", examples=["0 of 1"])
    sub_att: int | None = Field(
        default=None, description="Попытки сабмишенов", examples=[1]
    )
    ctrl: str | None = Field(
        default=None, description="Время контроля", examples=["0:30"]
    )


class FightStatCreateSchema(BaseModel):
    fighter_id: int = Field(description="ID бойца", examples=[10])
    round_num: int | None = Field(default=1, description="Номер раунда", examples=[1])
    kd: int | None = Field(default=0, description="Количество нокдаунов", examples=[0])
    sig_str: str | None = Field(
        default="0 of 0",
        description="Акцентированные удары",
        examples=["10 of 15"],
    )
    total_str: str | None = Field(
        default="0 of 0", description="Всего ударов", examples=["12 of 18"]
    )
    td: str | None = Field(
        default="0 of 0", description="Тейкдауны", examples=["1 of 1"]
    )
    sub_att: int | None = Field(
        default=0, description="Попытки сабмишенов", examples=[0]
    )
    ctrl: str | None = Field(
        default="0:00", description="Время контроля", examples=["2:15"]
    )


class TopStrikerSchema(BaseModel):
    fighter_id: int = Field(description="ID бойца", examples=[10])
    fighter_name: str = Field(description="Имя бойца", examples=["Max Holloway"])
    total_sig_str_landed: int = Field(
        description="Всего акцентированных ударов за карьеру", examples=[3122]
    )
    total_kd: int = Field(description="Всего нокдаунов", examples=[11])
    total_fights: int = Field(
        description="Количество проведённых боёв в базе", examples=[28]
    )

    model_config = ConfigDict(from_attributes=True)


class TopGrapplerSchema(BaseModel):
    fighter_id: int = Field(description="ID бойца", examples=[42])
    fighter_name: str = Field(description="Имя бойца", examples=["Khabib Nurmagomedov"])
    total_ctrl_sec: int = Field(
        description="Всего секунд контроля за карьеру", examples=[3540]
    )
    total_td_landed: int = Field(description="Всего успешных тейкдаунов", examples=[61])
    total_fights: int = Field(
        description="Количество проведённых боёв в базе", examples=[13]
    )

    model_config = ConfigDict(from_attributes=True)


class FastestFinishSchema(BaseModel):
    fight_id: int = Field(description="ID боя", examples=[105])
    winner_name: str = Field(description="Имя победителя", examples=["Jorge Masvidal"])
    weight_class: str = Field(
        description="Весовая категория", examples=["Welterweight"]
    )
    method: str = Field(description="Способ победы", examples=["KO/TKO"])
    round: str = Field(description="Раунд (1)", examples=["1"])
    time: str = Field(description="Время остановки боя", examples=["0:05"])

    model_config = ConfigDict(from_attributes=True)
