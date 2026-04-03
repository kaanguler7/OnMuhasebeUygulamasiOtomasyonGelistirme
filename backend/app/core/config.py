from functools import lru_cache
from pathlib import Path

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "On Muhasebe AI API"
    api_prefix: str = "/api"
    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 60
    refresh_token_expire_minutes: int = 60 * 24 * 7
    database_url: str = "mysql+pymysql://root:root@127.0.0.1:3306/onmuhasebe"
    bootstrap_schema: bool = False
    upload_root: str = "storage/uploads"
    task_mode: str = "inline"
    ocr_provider: str = "mock"
    llm_provider: str = "heuristic"
    mail_provider: str = "console"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    mistral_api_key: str | None = None
    mistral_model: str = "mistral-small-3.2"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_sender: str = "noreply@example.com"
    smtp_use_tls: bool = False
    smtp_use_ssl: bool = False
    demo_admin_email: str = "admin@example.com"
    demo_admin_password: str = "Admin123!"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="ONMUHASEBE_",
        case_sensitive=False,
    )

    @computed_field
    @property
    def upload_path(self) -> Path:
        return Path(self.upload_root)


@lru_cache
def get_settings() -> Settings:
    return Settings()
