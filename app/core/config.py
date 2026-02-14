# app/core/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    BOT_TOKEN: str
    JWT_SECRET: str
    JWT_EXPIRE_MIN: int = 60
    FRONTEND_ORIGIN: str
    DATABASE_URL: str
    ANON_SALT: str = "change-me"


settings = Settings()
