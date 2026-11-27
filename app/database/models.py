from sqlalchemy import String, Integer, ForeignKey, Text, Float, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, DeclarativeBase
from datetime import datetime, timezone


class Base(DeclarativeBase):
    pass


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    date: Mapped[str] = mapped_column(String(100), nullable=True)
    location: Mapped[str] = mapped_column(String(255), nullable=True)
    url: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),  # перевод времени в удобное
        server_default=func.now(),  # значение по умолчанию
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),  # что будет происходить при любой записи
    )


class Fighter(Base):
    __tablename__ = "fighters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    height: Mapped[float] = mapped_column(nullable=True)
    weight: Mapped[str] = mapped_column(String(50), nullable=True)
    reach: Mapped[str] = mapped_column(String(50), nullable=True)
    stance: Mapped[str] = mapped_column(String(50), nullable=True)
    dob: Mapped[str] = mapped_column(String(50), nullable=True)
    url: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


class Fight(Base):
    __tablename__ = "fights"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id"), nullable=False)
    fighter1_id: Mapped[int] = mapped_column(ForeignKey("fighters.id"), nullable=False)
    fighter2_id: Mapped[int] = mapped_column(ForeignKey("fighters.id"), nullable=False)
    winner_id: Mapped[int | None] = mapped_column(
        ForeignKey("fighters.id"), nullable=True
    )

    weight_class: Mapped[str] = mapped_column(String(100), nullable=True)
    method: Mapped[str] = mapped_column(String(255), nullable=True)
    round: Mapped[str] = mapped_column(String(20), nullable=True)
    time: Mapped[str] = mapped_column(String(20), nullable=True)
    url: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


class FightStat(Base):
    __tablename__ = "fight_stats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    fight_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("fights.id", ondelete="CASCADE"), nullable=False
    )
    fighter_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("fighters.id", ondelete="CASCADE"), nullable=False
    )
    round_num: Mapped[int] = mapped_column(Integer, nullable=False)
    kd: Mapped[int] = mapped_column(Integer, default=0)

    # Новые числовые колонки
    sig_str_landed: Mapped[int] = mapped_column(Integer, default=0)
    sig_str_att: Mapped[int] = mapped_column(Integer, default=0)
    total_str_landed: Mapped[int] = mapped_column(Integer, default=0)
    total_str_att: Mapped[int] = mapped_column(Integer, default=0)
    td_landed: Mapped[int] = mapped_column(Integer, default=0)
    td_att: Mapped[int] = mapped_column(Integer, default=0)
    sub_att: Mapped[int] = mapped_column(Integer, default=0)
    ctrl_sec: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
