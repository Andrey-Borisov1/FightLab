from sqlalchemy.ext.asyncio import AsyncSession
from app.analytics.scoring import calculate_fighter_rating


async def predict_matchup(session: AsyncSession, f1_id: int, f2_id: int):
    # 1. Получаем рейтинги обоих бойцов
    r1 = await calculate_fighter_rating(session, f1_id)
    r2 = await calculate_fighter_rating(session, f2_id)

    if not r1 or not r2:
        return None

    # 2. Базовый расчет вероятности (формула Эло-лайт)
    # Суммируем общие баллы и смотрим долю каждого
    total_overall = r1["overall"] + r2["overall"]
    f1_prob = round((r1["overall"] / total_overall) * 100, 1)
    f2_prob = round(100.0 - f1_prob, 1)

    # 3. Определяем метод победы
    # Если у лидера высокая мощь - KO, если борьба - Submission, иначе Decision
    leader = r1 if f1_prob >= f2_prob else r2
    if leader["power"] > 75:
        method = "KO/TKO"
    elif leader["grappling"] > 75:
        method = "Submission"
    else:
        method = "Decision"

    factors = []

    # 1. Ударка
    if abs(r1["striking"] - r2["striking"]) >= 10:
        better = (
            r1["fighter_name"]
            if r1["striking"] > r2["striking"]
            else r2["fighter_name"]
        )
        factors.append(f"{better} обладает ощутимым преимуществом в стойке.")

    # 2. Борьба
    if abs(r1["grappling"] - r2["grappling"]) >= 10:
        better = (
            r1["fighter_name"]
            if r1["grappling"] > r2["grappling"]
            else r2["fighter_name"]
        )
        factors.append(f"Преимущество в партере и контроле на стороне {better}.")

    # 3. Мощь (Нокаутирующая сила)
    if abs(r1["power"] - r2["power"]) >= 10:
        better = r1["fighter_name"] if r1["power"] > r2["power"] else r2["fighter_name"]
        factors.append(f"{better} имеет более высокий потенциал для нокаута.")

    # 4. Выносливость (симметричная проверка)
    if abs(r1["stamina"] - r2["stamina"]) >= 10:
        better = (
            r1["fighter_name"] if r1["stamina"] > r2["stamina"] else r2["fighter_name"]
        )
        factors.append(f"{better} лучше сохраняет темп в затяжных боях.")

    # 5. Фоллбек, если бойцы очень равные
    if not factors:
        factors.append(
            "Бойцы обладают очень близким уровнем навыков. Ожидается равный поединок."
        )

    # зрелищность
    avg_power = (r1["power"] + r2["power"]) / 2
    avg_striking = (r1["striking"] + r2["striking"]) / 2
    # Интрига: чем ближе разница вероятностей к 0, тем ближе бой к 50/50
    prob_diff = abs(f1_prob - f2_prob) / 100.0  # приводим к диапазону 0.0 - 1.0
    competitiveness = 1.0 - prob_diff
    raw_score = (avg_power * 0.4) + (avg_striking * 0.4) + (competitiveness * 100 * 0.2)
    excitement_score = max(1, min(10, round(raw_score / 10)))

    return {
        "fighter1_id": f1_id,
        "fighter2_id": f2_id,
        "fighter1_name": r1["fighter_name"],
        "fighter2_name": r2["fighter_name"],
        "fighter1_win_prob": f1_prob,
        "fighter2_win_prob": f2_prob,
        "predicted_method": method,
        "key_factors": factors,
        "excitement_score": excitement_score,
    }
