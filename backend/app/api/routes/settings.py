from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import get_current_company_user
from app.models.reference import NotificationStatus
from app.schemas.common import MessageResponse
from app.schemas.settings import MailSettingsOut, MailSettingsUpdate, TestEmailRequest
from app.services.audit import record_audit_log
from app.services.mailer import emit_notification
from app.services.reference_data import build_code_map
from app.services.settings_store import get_mail_settings, save_mail_settings


router = APIRouter()


@router.get("/mail-config", response_model=MailSettingsOut)
def read_mail_config(
    company_user=Depends(get_current_company_user),
) -> MailSettingsOut:
    return get_mail_settings()


@router.put("/mail-config", response_model=MailSettingsOut)
def update_mail_config(
    payload: MailSettingsUpdate,
    company_user=Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> MailSettingsOut:
    result = save_mail_settings(payload)
    record_audit_log(
        db,
        user_id=company_user.user_id,
        entity_name="settings",
        entity_id=company_user.company_id,
        action_code="update_mail_config",
        after={
            "mail_provider": payload.mail_provider,
            "smtp_host": payload.smtp_host,
            "smtp_port": payload.smtp_port,
            "smtp_username": payload.smtp_username,
            "smtp_sender": payload.smtp_sender,
            "smtp_use_tls": payload.smtp_use_tls,
            "smtp_use_ssl": payload.smtp_use_ssl,
            "smtp_password_changed": payload.smtp_password is not None or payload.clear_smtp_password,
        },
    )
    db.commit()
    return result


@router.post("/test-email", response_model=MessageResponse)
def test_email(
    payload: TestEmailRequest | None = None,
    company_user=Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    settings = get_settings()
    request = payload or TestEmailRequest()
    recipient = request.recipient_email or settings.demo_admin_email
    event = emit_notification(
        db,
        company_id=company_user.company_id,
        notification_code="approved",
        recipient_email=recipient,
        subject=request.subject,
        body=request.body,
        document_id=None,
    )
    db.commit()

    notification_statuses = build_code_map(db, NotificationStatus)
    record_audit_log(
        db,
        user_id=company_user.user_id,
        entity_name="settings",
        entity_id=company_user.company_id,
        action_code="test_email",
        after={"recipient_email": recipient, "status": notification_statuses.get(event.status_id, "unknown")},
    )
    db.commit()
    if notification_statuses.get(event.status_id) != "sent":
        raise HTTPException(status_code=502, detail=event.error_message or "SMTP gonderimi basarisiz.")
    return MessageResponse(message=f"Deneme e-postasi gonderildi: {recipient}")
