from os import getenv
from pathlib import Path
from pydantic import SecretStr
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent.parent
load_dotenv(
    BASE_DIR / ".env"
)  # закинет все что есть в .env в окружение, os взаимодействует с окружением. Также  пойдет от файла settings в app и в корень проекта за .env


class Settings:
    URL: str = getenv(
        "URL", "http://www.ufcstats.com/statistics/events/completed?page=all"
    )
    POSTGRES_USER: str = getenv(
        "POSTGRES_USER", "fightlab"
    )  # 2 параметр значение по умолчанию
    POSTGRES_PASSWORD: str = getenv("POSTGRES_PASSWORD", "fightlab")
    POSTGRES_DB: str = getenv("POSTGRES_DB", "fightlab")
    POSTGRES_HOST: str = getenv("POSTGRES_HOST", "localhost")
    POSTGRES_PORT: str = getenv("POSTGRES_PORT", "5432")

    SECRET_KEY: SecretStr = SecretStr(getenv("SECRET_KEY", "super-secret-key-12345"))

    @property  # С @property: ты обращаешься к нему как к обычному полю: SETTINGS.DATABASE_URL (без скобок!).
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


SETTINGS = Settings()
