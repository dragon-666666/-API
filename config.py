"""应用配置 — 读取 .env 环境变量"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./finance_tracker.db"
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    app_name: str = "记账 App API"
    debug: bool = True

    class Config:
        env_file = ".env"
        extra = "allow"


settings = Settings()
