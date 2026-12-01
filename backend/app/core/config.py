from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Student Academic Portal API"
    environment: str = "development"
    debug: bool = False
    secret_key: str = "change-me-in-production"

    firebase_database_url: str = "https://bulletin-etudiant-default-rtdb.europe-west1.firebasedatabase.app/"
    firebase_service_account_json: str = ""

    frontend_origin: str = "http://localhost:3000"
    cookie_secure: bool = False
    cookie_samesite: str = "lax"
    session_ttl_seconds: int = 28800

    pdf_max_concurrency: int = 2
    pdf_timeout_seconds: int = 30

    institution_name: str = "Institut National de Formation Supérieure Paramédicale Biskra"


@lru_cache
def get_settings() -> Settings:
    return Settings()
