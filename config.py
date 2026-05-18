# config.py
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Supabase
    supabase_url: str
    supabase_service_key: str
    supabase_storage_bucket: str = "photos"

    # JWT
    jwt_secret: str                  
    jwt_algorithm: str = "HS256"
    jwt_access_minutes: int = 15
    jwt_refresh_days: int = 30

    class Config:
        env_file = ".env"


settings = Settings()