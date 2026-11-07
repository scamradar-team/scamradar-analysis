from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    postgres_db: str = "scamradar_db"
    postgres_user: str = "scamradar_user"
    postgres_password: str = "change_me"
    database_url: str = "postgresql+psycopg2://scamradar_user:change_me@localhost:5432/scamradar_db"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
