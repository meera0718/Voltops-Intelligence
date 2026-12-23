from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "VoltOps Intelligence API"
    app_env: str = "development"
    debug: bool = True
    log_level: str = "INFO"

    postgres_host: str = "localhost"
    postgres_port: int = 5433
    postgres_db: str = "voltops_db"
    postgres_user: str = "voltops_user"
    postgres_password: str = "voltops_local_dev_pw"
    database_url: str = (
        "postgresql+psycopg://voltops_user:voltops_local_dev_pw@localhost:5433/voltops_db"
    )

    redis_host: str = "localhost"
    redis_port: int = 6380
    redis_url: str = "redis://localhost:6380/0"
    celery_broker_url: str = "redis://localhost:6380/1"
    celery_result_backend: str = "redis://localhost:6380/2"

    jwt_secret_key: str = "voltops-local-dev-change-in-production-32chars"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    # Google OAuth 2.0 / OIDC (secrets strictly via backend env)
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:5173/login"
    google_allow_auto_register: bool = True

    # SMTP Email Delivery & Verification
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "no-reply@voltops.io"
    smtp_use_tls: bool = True
    frontend_base_url: str = "http://localhost:5173"
    auth_require_email_verification: bool = False
    password_reset_expire_minutes: int = 30
    email_verification_expire_hours: int = 24

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
