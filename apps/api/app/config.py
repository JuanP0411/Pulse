from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg2://pulse:pulse@localhost:5432/pulse"
    redis_url: str = "redis://localhost:6379/0"
    check_queue_key: str = "pulse:checks"
    check_timeout_seconds: float = 10.0
    worker_concurrency: int = 4
    worker_poll_interval: float = 1.0
    suggest_rate_limit_per_hour: int = 10
    cors_origins: str = "*"
    prune_days: int = 14


settings = Settings()
