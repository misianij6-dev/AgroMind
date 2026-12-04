"""Application settings, loaded from environment variables or backend/.env (NFR-019)."""
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    app_name: str = "AgroMind API"
    environment: str = "development"  # development | test | production
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db: str = "agromind"

    jwt_secret: str = Field(default="change-me-in-env", min_length=16)
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60 * 12
    password_reset_minutes: int = 30

    cors_origins: str = "http://localhost:5173"
    admin_emails: str = ""  # comma-separated; these accounts get the admin role on registration

    upload_dir: Path = BACKEND_DIR / "uploads"
    max_upload_bytes: int = 8 * 1024 * 1024
    artifacts_dir: Path = BACKEND_DIR / "model_artifacts"

    http_timeout_seconds: float = 20.0
    use_external_services: bool = True

    # Optional SMTP for password-reset e-mails. Without it, reset tokens are only logged in development.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    frontend_url: str = "http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def admin_email_set(self) -> set[str]:
        return {e.strip().lower() for e in self.admin_emails.split(",") if e.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
