from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    postgres_db: str = "scamradar_db"
    postgres_user: str = "scamradar_user"
    database_url: str = ""
    tracking_exchange: str = "scamradar.events"
    analysis_completed_routing_key: str = "analysis.completed.v1"
    outbox_poll_interval_seconds: float = Field(default=5.0, gt=0)
    outbox_batch_size: int = Field(default=20, gt=0)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
