from __future__ import annotations

from functools import lru_cache
import warnings
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    database_url: str = Field(
        default="postgresql+psycopg://agentia:agentia@localhost:5432/agentia",
        alias="DATABASE_URL",
    )
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")
    external_id_hash_salt: str = Field(default="dev-only-change-me", alias="EXTERNAL_ID_HASH_SALT")
    hash_salt: Optional[str] = Field(default=None, alias="HASH_SALT")
    min_aggregation_count: int = Field(default=50, alias="MIN_AGGREGATION_COUNT")
    cors_origins: str = Field(default="http://localhost:3000", alias="CORS_ORIGINS")
    brightdata_api_key: Optional[str] = Field(default=None, alias="BRIGHTDATA_API_KEY")
    brightdata_base_url: str = Field(default="https://api.brightdata.com", alias="BRIGHTDATA_BASE_URL")
    brightdata_poll_interval_seconds: int = Field(default=10, alias="BRIGHTDATA_POLL_INTERVAL_SECONDS")
    brightdata_timeout_seconds: int = Field(default=1800, alias="BRIGHTDATA_TIMEOUT_SECONDS")
    default_region: str = Field(default="Merlo", alias="DEFAULT_REGION")
    default_num_posts: int = Field(default=10, alias="DEFAULT_NUM_POSTS")
    default_top_posts_for_comments: int = Field(default=20, alias="DEFAULT_TOP_POSTS_FOR_COMMENTS")
    brightdata_save_raw: bool = Field(default=False, alias="BRIGHTDATA_SAVE_RAW")
    brightdata_raw_dir: str = Field(default="data/raw", alias="BRIGHTDATA_RAW_DIR")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def effective_hash_salt(self) -> str:
        salt = self.hash_salt or self.external_id_hash_salt
        if salt == "dev-only-change-me":
            warnings.warn("Using development HASH_SALT/EXTERNAL_ID_HASH_SALT.", RuntimeWarning, stacklevel=2)
        return salt


@lru_cache
def get_settings() -> Settings:
    return Settings()
