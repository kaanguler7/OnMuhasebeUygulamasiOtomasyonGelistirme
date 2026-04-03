import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.models.reference import NotificationStatus
from app.schemas.settings import MailSettingsUpdate
from app.services import settings_store
from app.services.mailer import emit_notification
from app.services.reference_data import build_code_map


def test_save_mail_settings_persists_env(monkeypatch) -> None:
    env_path = Path("tests/.tmp_mail_settings.env")
    env_path.write_text("ONMUHASEBE_LLM_PROVIDER=heuristic\n", encoding="utf-8")
    monkeypatch.setattr(settings_store, "ENV_FILE_PATH", env_path)

    previous = {
        key: os.environ.get(key)
        for key in (
            "ONMUHASEBE_MAIL_PROVIDER",
            "ONMUHASEBE_SMTP_HOST",
            "ONMUHASEBE_SMTP_PORT",
            "ONMUHASEBE_SMTP_USERNAME",
            "ONMUHASEBE_SMTP_PASSWORD",
            "ONMUHASEBE_SMTP_SENDER",
            "ONMUHASEBE_SMTP_USE_TLS",
            "ONMUHASEBE_SMTP_USE_SSL",
        )
    }

    try:
        result = settings_store.save_mail_settings(
            MailSettingsUpdate(
                mail_provider="smtp",
                smtp_host="smtp.example.com",
                smtp_port=587,
                smtp_username="robot@example.com",
                smtp_password="secret",
                clear_smtp_password=False,
                smtp_sender="robot@example.com",
                smtp_use_tls=True,
                smtp_use_ssl=False,
            )
        )
        content = env_path.read_text(encoding="utf-8")
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        if env_path.exists():
            env_path.unlink()

    assert "ONMUHASEBE_MAIL_PROVIDER=smtp" in content
    assert "ONMUHASEBE_SMTP_HOST=smtp.example.com" in content
    assert "ONMUHASEBE_SMTP_PASSWORD=secret" in content
    assert result.smtp_password_set is True


def test_emit_notification_uses_smtp_provider(
    monkeypatch, auth_token: str
) -> None:
    assert auth_token
    monkeypatch.setenv("ONMUHASEBE_MAIL_PROVIDER", "smtp")
    monkeypatch.setenv("ONMUHASEBE_SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("ONMUHASEBE_SMTP_PORT", "587")
    monkeypatch.setenv("ONMUHASEBE_SMTP_USERNAME", "robot@example.com")
    monkeypatch.setenv("ONMUHASEBE_SMTP_PASSWORD", "secret")
    monkeypatch.setenv("ONMUHASEBE_SMTP_SENDER", "robot@example.com")
    monkeypatch.setenv("ONMUHASEBE_SMTP_USE_TLS", "true")
    monkeypatch.setenv("ONMUHASEBE_SMTP_USE_SSL", "false")

    sent: dict[str, str] = {}

    def fake_send(subject: str, body: str, recipient: str) -> None:
        sent["subject"] = subject
        sent["body"] = body
        sent["recipient"] = recipient

    monkeypatch.setattr("app.services.mailer.send_smtp_mail", fake_send)

    from app.core.config import get_settings

    get_settings.cache_clear()
    with SessionLocal() as db:
        event = emit_notification(
            db,
            company_id=1,
            notification_code="approved",
            recipient_email="test@example.com",
            subject="SMTP deneme",
            body="Merhaba",
        )
        db.commit()

    with SessionLocal() as db:
        notification_statuses = build_code_map(db, NotificationStatus)
    assert notification_statuses[event.status_id] == "sent"
    assert sent["recipient"] == "test@example.com"


def test_test_email_route_surfaces_smtp_errors(
    client: TestClient, monkeypatch, auth_headers: dict[str, str]
) -> None:
    monkeypatch.setenv("ONMUHASEBE_MAIL_PROVIDER", "smtp")
    monkeypatch.setenv("ONMUHASEBE_SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("ONMUHASEBE_SMTP_PORT", "587")
    monkeypatch.setenv("ONMUHASEBE_SMTP_SENDER", "robot@example.com")
    monkeypatch.setenv("ONMUHASEBE_SMTP_USE_TLS", "true")
    monkeypatch.setenv("ONMUHASEBE_SMTP_USE_SSL", "false")
    monkeypatch.setattr(
        "app.services.mailer.send_smtp_mail",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("smtp boom")),
    )

    from app.core.config import get_settings

    get_settings.cache_clear()
    response = client.post(
        "/api/settings/test-email",
        headers=auth_headers,
        json={"recipient_email": "ops@example.com"},
    )

    assert response.status_code == 502
    assert "smtp boom" in response.text
