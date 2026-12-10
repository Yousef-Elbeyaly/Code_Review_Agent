from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    api_key: str = "sk-73c47531a58a8b139e485db019f8dde2"
    chat_model: str = "Qwen3.8-27B-FP8"
    embedding_model: str = "text-embedding-3-small"
    base_url: Optional[str] = "https://backend.sovereigneg.com/v1"
    github_token: Optional[str] = ""

@lru_cache
def get_settings() -> Settings:
    return Settings()