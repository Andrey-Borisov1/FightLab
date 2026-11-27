# 1. Берем легкий официальный образ Linux с Python 3.12 и установленным uv
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

# 2. Указываем рабочую папку внутри контейнера
WORKDIR /app

# 3. Копируем только файлы зависимостей
COPY pyproject.toml uv.lock ./

# 4. Ставим только библиотеки (--no-install-project не требует README.md)
RUN uv sync --frozen --no-dev --no-install-project

# 5. Копируем весь код папки app и гарантируем наличие папки static
COPY ./app ./app
RUN mkdir -p /app/app/web/static

# 6. Открываем порт 8000
EXPOSE 8000

# 7. Запускаем FastAPI
CMD ["uv", "run", "--no-sync", "uvicorn", "app.core.main:app", "--host", "0.0.0.0", "--port", "8000"]