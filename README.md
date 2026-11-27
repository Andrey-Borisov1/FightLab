# 🥊 FightLab — UFC Analytics & Matchup Predictor

**FightLab** — это полнофункциональная асинхронная веб-платформа и REST API для глубокой аналитики боев **UFC**, оценки навыков бойцов по 100-балльной шкале и математического прогнозирования исходов поединков.

Проект самостоятельно собирает и структурирует статистику турниров, бойцов и детальных раундов с `ufcstats.com`, рассчитывает рейтинги в реальном времени и визуализирует данные с помощью интерактивных графиков.

## 👨‍💻 Контакты автора

```
🔱 Developer: Andorio1
✉️ Telegram: @Andorio1_Borisov
🐈‍⬛ GitHub: https://github.com/Andrey-Borisov1
```

---

## 🔥 Ключевые возможности (Features)

- **🕷 Собственный асинхронный скрапер и парсер (`Playwright` + `BeautifulSoup4`):**
  - Обход защиты и сбор истории турниров UFC, антропометрии бойцов и детальной статистики каждого раунда (нокдауны, акцентированные удары, тейкдауны, попытки сабмишенов, время контроля в партере).
- **📊 Система рейтингов бойцов (0–100):**
  - Динамический расчет 6 ключевых показателей на основе реальной статистики боев:
    - `Overall` (Общий рейтинг)
    - `Striking` (Ударная техника)
    - `Grappling` (Борьба и партер)
    - `Power` (Нокаутирующая мощь)
    - `Defense` (Защита)
    - `Stamina` (Выносливость / Кардио)
  - Визуализация профиля бойца через пятиугольную радарную диаграмму (**Chart.js**).
- **🔮 Предиктор боев (Matchup Predictor & MMA Math):**
  - Расчет вероятности победы в процентах (`Tug-of-War` шкала), ожидаемого метода победы (`KO/TKO`, `Submission`, `Decision`), индекса зрелищности и ключевых факторов боя.
  - Наложение радарных диаграмм двух бойцов друг на друга и таблица **Tale of the Tape**.
  - Автоматический поиск **истории личных встреч (Head-to-Head)** и сравнение выступлений против **общих соперников (MMA Math)**.
- **📈 Пораундовый разбор каждого боя (`/fight/{id}`):**
  - Полосы перетягивания инициативы по всем метрикам, столбчатая диаграмма акцентированных ударов по раундам и детальная таблица каждого раунда.
- **🏆 Лидерборды и Рекорды боев (`/leaderboards` и `/records`):**
  - Топ лучших ударников, борцов, самых быстрых финишей, а также рейтинг самых жестких одиночных рубок по ударам, нокдаунам и тейкдаунам.
- **⚡ Полноценный REST API + JWT-авторизация:**
  - Документация Swagger UI (`/docs`), фильтрация бойцов по множеству параметров, пагинация и защищенные эндпоинты модификации данных.

---

## 🛠 Технологический стек

- **Язык:** Python 3.12
- **Пакетный менеджер:** `uv`
- **Backend Framework:** FastAPI + Uvicorn
- **База данных и ORM:** PostgreSQL + SQLAlchemy 2.0 (Async) + `asyncpg` + Alembic
- **Data Engineering (Scraping):** Playwright (Async) + BeautifulSoup4 + `lxml`
- **Frontend (SSR):** Jinja2 Templates + Pico.css + Chart.js
- **Безопасность:** PyJWT + `bcrypt`
- **DevOps & Деплой:** Docker + Coolify (Linux VDS)

---

## 🚀 Быстрый старт и установка

### 1. Клонирование репозитория
```bash
git clone https://github.com/Andrey-Borisov1/FightLab.git
cd FightLab
```

### 2. Установка зависимостей через `uv`
```bash
uv sync
```

### 3. Настройка переменных окружения (`.env`)
Создайте файл `.env` в корне проекта:
```env
POSTGRES_USER=fightlab
POSTGRES_PASSWORD=your_secure_password
POSTGRES_DB=fightlab
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
SECRET_KEY=your_jwt_secret_key
```

### 4. Инициализация базы данных и применение миграций
```bash
uv run python -m app.database.engine
# или через Alembic:
uv run alembic upgrade head
```

### 5. Запуск скрапера для наполнения БД (опционально)
```bash
uv run playwright install chromium
uv run python -m app.scraper
```

### 6. Запуск веб-сервера FastAPI
```bash
uv run uvicorn app.core.main:app --reload
```

После запуска:
- 🌐 **Веб-интерфейс FightLab:** `http://127.0.0.1:8000`
- 📄 **Swagger API документация:** `http://127.0.0.1:8000/docs`

---

## 🐳 Запуск через Docker

```bash
docker build -t fightlab .
docker run -p 8000:8000 --env-file .env fightlab
```

