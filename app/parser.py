import re
from typing import Any
from bs4 import BeautifulSoup, Tag


def parse_height_to_float(raw_height: str) -> float | None:
    """
    Конвертирует рост из формата UFCStats ('6\' 4"') в сантиметры (float) для колонки FLOAT в PostgreSQL.
    Если данных нет ('' или '--'), возвращает None (запишется в БД как NULL).
    """
    cleaned = raw_height.strip()
    if not cleaned or cleaned == "--":
        return None

    # Ищем футы и дюймы: например, 6' 4"
    match = re.search(r"(\d+)\s*'\s*(\d+)", cleaned)
    if match:
        feet = int(match.group(1))
        inches = int(match.group(2))
        return round((feet * 12 + inches) * 2.54, 2)

    # На случай если там уже просто число
    try:
        return float(cleaned)
    except ValueError:
        return None


def parse_height_to_cm(raw_height: str) -> float | None:
    """Переводит '6\' 4"' в float (193.04). Если данных нет или '--', возвращает None."""
    cleaned = raw_height.strip()
    if not cleaned or cleaned == "--":
        return None

    match = re.search(
        r"(\d+)\s*'\s*(\d+)", cleaned
    )  # первое число последовательность цифр, пробельные символы, ищет второе число
    if match:
        feet = int(match.group(1))
        inches = int(match.group(2))
        return round((feet * 12 + inches) * 2.54, 2)

    try:
        return float(cleaned)
    except ValueError:
        return None


def parse_events_list(html: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(html, "lxml")
    events: list[dict[str, str]] = []
    table = soup.find("table", class_="b-statistics__table-events")
    if not table:
        return []

    trs = table.find_all("tr")
    for row in trs[2:]:
        a = row.find("a")
        if not a:
            continue
        name = a.text.strip()
        url = str(a.get("href", "")).strip()
        date_tag = row.find("span", class_="b-statistics__date")
        date = date_tag.text.strip() if date_tag else ""
        cols = row.find_all("td")
        location = cols[1].text.strip() if len(cols) > 1 else ""

        events.append(
            {
                "name": name,
                "date": date,
                "location": location,
                "url": url,
            }
        )
    return events


def parse_event_details(html: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(html, "lxml")
    table = soup.find("table", class_="b-fight-details__table")
    if not table:
        return []

    tbody = table.find("tbody")
    if not tbody:
        return []

    trs = tbody.find_all("tr")
    fights: list[dict[str, str]] = []
    for row in trs:
        cols = row.find_all("td")
        if len(cols) < 10:
            continue
        fighters = cols[1].find_all("a")
        if len(fighters) < 2:
            continue

        fighter1_name = fighters[0].text.strip()
        fighter2_name = fighters[1].text.strip()
        fighter1_url = str(fighters[0].get("href", "")).strip()
        fighter2_url = str(fighters[1].get("href", "")).strip()
        fight_url = str(row.get("data-link", "")).strip()

        weight = cols[6].text.strip()
        ways_to_win = cols[7].get_text(separator=" ", strip=True)
        round_val = cols[8].get_text(separator=" ", strip=True)
        time_val = cols[9].get_text(separator=" ", strip=True)

        fights.append(
            {
                "fighter1_name": fighter1_name,
                "fighter2_name": fighter2_name,
                "fighter1_url": fighter1_url,
                "fighter2_url": fighter2_url,
                "fight": fight_url,
                "weight": weight,
                "ways_to_win": ways_to_win,
                "round": round_val,
                "time": time_val,
            }
        )
    return fights


def get_p_values(td: Tag) -> tuple[str, str]:
    paras = td.find_all("p")
    p1 = paras[0].text.strip() if len(paras) > 0 else ""
    p2 = paras[1].text.strip() if len(paras) > 1 else ""
    return p1, p2


def parse_fight_details(html: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    persons = soup.find_all("div", class_="b-fight-details__person")
    winner_name = ""
    loser_name = ""

    for person in persons:
        status_tag = person.find("i", class_="b-fight-details__person-status")
        name_tag = person.find("a", class_="b-fight-details__person-link")
        if not status_tag or not name_tag:
            continue
        status = status_tag.text.strip().upper()
        name = name_tag.text.strip()
        if status == "W":
            winner_name = name
        elif status == "L":
            loser_name = name

    tables = soup.find_all("table", class_="b-fight-details__table")
    if not tables:
        return {"winner": winner_name, "loser": loser_name, "rounds": []}

    # На ufcstats таблица по раундам (tables[0]) имеет один <tbody>, внутри которого каждый <tr> — это раунд
    tbody = tables[0].find("tbody")
    if not tbody:
        return {"winner": winner_name, "loser": loser_name, "rounds": []}

    all_tbodies = tables[0].find_all("tbody")
    round_tbodies = all_tbodies[1:] if len(all_tbodies) > 1 else []

    rounds = []
    for round_num, tr in enumerate(round_tbodies, start=1):
        cols = tr.find_all("td")
        if len(cols) < 10:
            continue

        f1_name, f2_name = get_p_values(cols[0])
        f1_kd, f2_kd = get_p_values(cols[1])
        f1_sig, f2_sig = get_p_values(cols[2])
        f1_tot, f2_tot = get_p_values(cols[4])
        f1_td, f2_td = get_p_values(cols[5])
        f1_sub, f2_sub = get_p_values(cols[7])
        f1_ctrl, f2_ctrl = get_p_values(cols[9])

        rounds.append(
            {
                "round": round_num,
                "fighter1": {
                    "name": f1_name,
                    "kd": f1_kd,
                    "sig_str": f1_sig,
                    "total_str": f1_tot,
                    "td": f1_td,
                    "sub_att": f1_sub,
                    "ctrl": f1_ctrl,
                },
                "fighter2": {
                    "name": f2_name,
                    "kd": f2_kd,
                    "sig_str": f2_sig,
                    "total_str": f2_tot,
                    "td": f2_td,
                    "sub_att": f2_sub,
                    "ctrl": f2_ctrl,
                },
            }
        )

    return {"winner": winner_name, "loser": loser_name, "rounds": rounds}


def parse_fighter_details(html: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "lxml")
    name_tag = soup.find("span", class_="b-content__title-highlight")
    name = name_tag.text.strip() if name_tag else ""

    items = soup.find_all("li", class_="b-list__box-list-item")
    raw_height = ""
    weight = reach = stance = dob = ""

    for item in items:
        text = " ".join(item.text.split())
        text_lower = text.lower()

        if "height:" in text_lower:
            raw_height = text.split(":", 1)[-1].strip()
        elif "weight:" in text_lower:
            val = text.split(":", 1)[-1].strip()
            weight = "" if val == "--" else val
        elif "reach:" in text_lower:
            val = text.split(":", 1)[-1].strip()
            reach = "" if val == "--" else val
        elif "stance:" in text_lower:
            val = text.split(":", 1)[-1].strip()
            stance = "" if val == "--" else val
        elif "dob:" in text_lower:
            val = text.split(":", 1)[-1].strip()
            dob = "" if val == "--" else val

    return {
        "name": name,
        "height": parse_height_to_cm(
            raw_height
        ),  # Теперь здесь float или None, база не упадет!
        "weight": "" if weight == "--" else weight,
        "reach": "" if reach == "--" else reach,
        "stance": "" if stance == "--" else stance,
        "dob": "" if dob == "--" else dob,
    }
