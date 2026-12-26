from functools import lru_cache

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()  # also exposes the per-publisher variables through os.environ


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./news.db"
    cors_origins: str = "http://localhost:5173"
    refresh_minutes: int = 15
    scheduler_enabled: bool = True
    admin_token: str = ""
    cache_seconds: int = 60
    retention_days: int = 14
    user_agent: str = "SeithiNewsAggregator/1.0"


@lru_cache
def get_settings() -> Settings:
    return Settings()
