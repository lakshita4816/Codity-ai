from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://postgres:postgres@postgres:5432/jobscheduler"
    SECRET_KEY: str = "super-secret-jwt-key-change-in-production-min32chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    WORKER_LEASE_SECONDS: int = 30
    LEASE_SWEEP_INTERVAL_SECONDS: int = 5
    CRON_TICK_INTERVAL_SECONDS: int = 30
    STALE_WORKER_THRESHOLD_SECONDS: int = 60
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:80",
        "http://frontend:80",
    ]

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
