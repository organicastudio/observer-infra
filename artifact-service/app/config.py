from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="OBS_", extra="ignore")
    database_url: str = "postgresql+asyncpg://observer:observer@localhost:5432/observer"
    api_title: str = "Observer Artifact Authority"
    api_version: str = "0.1.0"
    neo4j_uri: str | None = None
    neo4j_user: str | None = None
    neo4j_password: str | None = None
    qdrant_url: str | None = None
    qdrant_api_key: str | None = None
    qdrant_collection: str = "observer_artifacts"

@lru_cache
def get_settings() -> Settings:
    return Settings()
