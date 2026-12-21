from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = "postgresql+psycopg://autofinance:autofinance@localhost:5440/autofinance"
    environment: str = "development"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:8080,http://localhost:5173"
    admin_api_key: str = ""

    rate_limit_per_minute: int = Field(default=300, ge=1)
    write_rate_limit_per_minute: int = Field(default=10, ge=1)

    # The synthetic market publishes a new catalog every day at this local hour.
    market_publish_hour: int = Field(default=6, ge=0, le=23)
    market_history_days: int = Field(default=120, ge=1, le=730)
    etl_interval_hours: float = Field(default=24, ge=1)
    etl_min_active_ratio: float = Field(default=0.5, ge=0, le=1)
    data_dir: str = "data"
    # Built React app served by the API, so one service runs everything. Empty: API only.
    static_dir: str = ""
    # Refresh the catalog from a thread inside the API (one process, so no separate worker).
    run_scheduler: bool = False

    @field_validator("database_url")
    @classmethod
    def _use_psycopg(cls, url: str) -> str:
        # Hosting providers hand out postgres:// URLs; SQLAlchemy needs the driver name.
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix) :]
        return url

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
