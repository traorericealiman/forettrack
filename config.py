# config.py
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Supabase
    supabase_url: str
    supabase_service_key: str
    supabase_storage_bucket: str = "photos"

    # JWT
    jwt_secret: str = "CHANGE_ME_IN_PRODUCTION_USE_A_LONG_RANDOM_STRING"
    jwt_algorithm: str = "HS256"
    jwt_access_minutes: int = 15       # access token : 15 min
    jwt_refresh_days: int = 30         # refresh token : 30 jours

    class Config:
        env_file = ".env"


settings = Settings()