import os
from pathlib import Path

from app.core.config import get_settings
from app.schemas.settings import (
    IntegrationSettingsOut,
    IntegrationSettingsUpdate,
    MailSettingsOut,
    MailSettingsUpdate,
    SystemSettingsOut,
    SystemSettingsUpdate,
)


ENV_FILE_PATH = Path(__file__).resolve().parents[2] / ".env"


def get_mail_settings() -> MailSettingsOut:
    settings = get_settings()
    return MailSettingsOut(
        mail_provider=settings.mail_provider,
        smtp_host=settings.smtp_host,
        smtp_port=settings.smtp_port,
        smtp_username=settings.smtp_username,
        smtp_sender=settings.smtp_sender,
        smtp_use_tls=settings.smtp_use_tls,
        smtp_use_ssl=settings.smtp_use_ssl,
        smtp_password_set=bool(settings.smtp_password),
        default_test_recipient=settings.demo_admin_email,
    )


def save_mail_settings(payload: MailSettingsUpdate) -> MailSettingsOut:
    updates: dict[str, str] = {
        "ONMUHASEBE_MAIL_PROVIDER": payload.mail_provider,
        "ONMUHASEBE_SMTP_HOST": payload.smtp_host.strip(),
        "ONMUHASEBE_SMTP_PORT": str(payload.smtp_port),
        "ONMUHASEBE_SMTP_USERNAME": _clean_nullable(payload.smtp_username),
        "ONMUHASEBE_SMTP_SENDER": str(payload.smtp_sender).strip(),
        "ONMUHASEBE_SMTP_USE_TLS": str(payload.smtp_use_tls).lower(),
        "ONMUHASEBE_SMTP_USE_SSL": str(payload.smtp_use_ssl).lower(),
    }
    if payload.clear_smtp_password:
        updates["ONMUHASEBE_SMTP_PASSWORD"] = ""
    elif payload.smtp_password is not None:
        updates["ONMUHASEBE_SMTP_PASSWORD"] = payload.smtp_password

    _write_env_values(updates)
    get_settings.cache_clear()
    return get_mail_settings()


def get_system_settings() -> SystemSettingsOut:
    settings = get_settings()
    return SystemSettingsOut(
        ocr_provider=settings.ocr_provider,
        llm_provider=settings.llm_provider,
        openai_model=settings.openai_model,
        mistral_model=settings.mistral_model,
        openai_api_key_set=bool(settings.openai_api_key),
        mistral_api_key_set=bool(settings.mistral_api_key),
        demo_admin_email=settings.demo_admin_email,
    )


def save_system_settings(payload: SystemSettingsUpdate) -> SystemSettingsOut:
    updates: dict[str, str] = {
        "ONMUHASEBE_OCR_PROVIDER": payload.ocr_provider,
        "ONMUHASEBE_LLM_PROVIDER": payload.llm_provider,
        "ONMUHASEBE_OPENAI_MODEL": payload.openai_model.strip(),
        "ONMUHASEBE_MISTRAL_MODEL": payload.mistral_model.strip(),
        "ONMUHASEBE_DEMO_ADMIN_EMAIL": str(payload.demo_admin_email).strip(),
    }
    if payload.clear_openai_api_key:
        updates["ONMUHASEBE_OPENAI_API_KEY"] = ""
    elif payload.openai_api_key is not None:
        updates["ONMUHASEBE_OPENAI_API_KEY"] = payload.openai_api_key

    if payload.clear_mistral_api_key:
        updates["ONMUHASEBE_MISTRAL_API_KEY"] = ""
    elif payload.mistral_api_key is not None:
        updates["ONMUHASEBE_MISTRAL_API_KEY"] = payload.mistral_api_key

    _write_env_values(updates)
    get_settings.cache_clear()
    return get_system_settings()


def get_integration_settings() -> IntegrationSettingsOut:
    settings = get_settings()
    return IntegrationSettingsOut(
        accounting_provider=settings.accounting_provider,
        accounting_base_url=settings.accounting_base_url,
        accounting_username=settings.accounting_username,
        accounting_company_code=settings.accounting_company_code,
        accounting_auto_export=settings.accounting_auto_export,
        accounting_api_key_set=bool(settings.accounting_api_key),
        accounting_password_set=bool(settings.accounting_password),
    )


def save_integration_settings(payload: IntegrationSettingsUpdate) -> IntegrationSettingsOut:
    updates: dict[str, str] = {
        "ONMUHASEBE_ACCOUNTING_PROVIDER": payload.accounting_provider,
        "ONMUHASEBE_ACCOUNTING_BASE_URL": payload.accounting_base_url.strip(),
        "ONMUHASEBE_ACCOUNTING_USERNAME": _clean_nullable(payload.accounting_username),
        "ONMUHASEBE_ACCOUNTING_COMPANY_CODE": _clean_nullable(payload.accounting_company_code),
        "ONMUHASEBE_ACCOUNTING_AUTO_EXPORT": str(payload.accounting_auto_export).lower(),
    }
    if payload.clear_accounting_api_key:
        updates["ONMUHASEBE_ACCOUNTING_API_KEY"] = ""
    elif payload.accounting_api_key is not None:
        updates["ONMUHASEBE_ACCOUNTING_API_KEY"] = payload.accounting_api_key

    if payload.clear_accounting_password:
        updates["ONMUHASEBE_ACCOUNTING_PASSWORD"] = ""
    elif payload.accounting_password is not None:
        updates["ONMUHASEBE_ACCOUNTING_PASSWORD"] = payload.accounting_password

    _write_env_values(updates)
    get_settings.cache_clear()
    return get_integration_settings()


def _clean_nullable(value: str | None) -> str:
    return (value or "").strip()


def _write_env_values(updates: dict[str, str]) -> None:
    lines = ENV_FILE_PATH.read_text(encoding="utf-8").splitlines() if ENV_FILE_PATH.exists() else []
    key_positions: dict[str, int] = {}
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in line:
            continue
        key = line.split("=", 1)[0].strip()
        key_positions[key] = index

    for key, value in updates.items():
        rendered = f"{key}={value}"
        if key in key_positions:
            lines[key_positions[key]] = rendered
        else:
            lines.append(rendered)
        os.environ[key] = value

    ENV_FILE_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
