from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_SOURCE_URL = (
    "https://www.bgeneral.com/clasificados-bg/autos-nuevos/"
    "?search&tipo-de-auto&marca&precio-max=25000&post_type=auto-nuevo"
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = "postgresql+psycopg://autofinance:autofinance@localhost:5440/autofinance"
    environment: str = "development"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:8080,http://localhost:5173"
    admin_api_key: str = ""

    rate_limit_per_minute: int = Field(default=300, ge=1)
    write_rate_limit_per_minute: int = Field(default=10, ge=1)

    source_url: str = DEFAULT_SOURCE_URL
    store_image_urls: bool = False
    etl_interval_hours: float = Field(default=24, ge=1)
    etl_request_delay_seconds: float = Field(default=1.0, ge=0)
    etl_timeout_seconds: float = Field(default=60, gt=0)
    etl_max_attempts: int = Field(default=3, ge=1, le=5)
    etl_max_listing_passes: int = Field(default=8, ge=1, le=15)
    etl_detail_ttl_days: int = Field(default=7, ge=0)
    etl_min_active_ratio: float = Field(default=0.5, ge=0, le=1)
    data_dir: str = "data"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
