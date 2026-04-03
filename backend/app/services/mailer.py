import smtplib
from datetime import UTC, datetime
from email.message import EmailMessage

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.notification import NotificationEvent
from app.models.reference import NotificationStatus, NotificationType
from app.services.reference_data import get_reference_id


def send_console_mail(subject: str, body: str, recipient: str) -> None:
    print(f"[MAIL] to={recipient} subject={subject}\n{body}")


def send_smtp_mail(subject: str, body: str, recipient: str) -> None:
    settings = get_settings()
    message = EmailMessage()
    message["From"] = settings.smtp_sender
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)

    smtp_cls = smtplib.SMTP_SSL if settings.smtp_use_ssl else smtplib.SMTP
    with smtp_cls(settings.smtp_host, settings.smtp_port, timeout=30) as server:
        if not settings.smtp_use_ssl:
            server.ehlo()
            if settings.smtp_use_tls:
                server.starttls()
                server.ehlo()
        if settings.smtp_username:
            server.login(settings.smtp_username, settings.smtp_password or "")
        server.send_message(message)


def emit_notification(
    db: Session,
    company_id: int,
    notification_code: str,
    recipient_email: str,
    subject: str,
    body: str,
    document_id: int | None = None,
) -> NotificationEvent:
    notification_type = db.scalar(
        select(NotificationType).where(NotificationType.code == notification_code)
    )
    if not notification_type:
        raise ValueError(f"Bildirim türü bulunamadı: {notification_code}")

    settings = get_settings()
    status_code = "sent"
    error_message = None
    try:
        if settings.mail_provider == "console":
            send_console_mail(subject, body, recipient_email)
        elif settings.mail_provider == "smtp":
            send_smtp_mail(subject, body, recipient_email)
        else:
            raise ValueError(f"Unsupported mail provider: {settings.mail_provider}")
    except Exception as exc:
        status_code = "failed"
        error_message = str(exc)

    event = NotificationEvent(
        company_id=company_id,
        document_id=document_id,
        notification_type_id=notification_type.id,
        recipient_email=recipient_email,
        status_id=get_reference_id(db, NotificationStatus, status_code),
        sent_at=datetime.now(UTC) if status_code == "sent" else None,
        error_message=error_message,
    )
    db.add(event)
    db.flush()
    return event
