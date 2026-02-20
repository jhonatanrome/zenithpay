from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    DATABASE_URL: str = "postgresql+asyncpg://zenith:zenith@localhost:5432/zenithpay"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/v1"
    PROJECT_NAME: str = "ZenithPay"


settings = Settings()
