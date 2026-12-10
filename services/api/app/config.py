"""Runtime configuration, read from environment variables (and `.env` when present)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    # Empty by default so a missing secret fails the readiness check instead of
    # silently connecting with a well-known password.
    neo4j_password: str = ""

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "aegis"
    postgres_password: str = ""
    postgres_db: str = "aegis"
    readiness_timeout_seconds: int = 2


@lru_cache
def get_settings() -> Settings:
    return Settings()
