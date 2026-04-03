import os
from pathlib import Path

from app.core.config import get_settings
from app.schemas.settings import MailSettingsOut, MailSettingsUpdate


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
        "ONMUHASEBE_SMTP_USERNAME": (payload.smtp_username or "").strip(),
        "ONMUHASEBE_SMTP_SENDER": payload.smtp_sender.strip(),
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
