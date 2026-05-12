from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_admin_company_user
from app.models.all_models import AuditLog, CompanyUser, User
from app.schemas.activity import ActivityLogOut
from app.services.audit import parse_audit_payload


router = APIRouter()


@router.get("/logs", response_model=list[ActivityLogOut])
def list_activity_logs(
    limit: int = Query(default=100, ge=1, le=500),
    entity_name: str | None = None,
    action_code: str | None = None,
    user_id: int | None = None,
    document_id: int | None = None,
    company_user: CompanyUser = Depends(get_current_admin_company_user),
    db: Session = Depends(get_db),
) -> list[ActivityLogOut]:
    stmt = (
        select(AuditLog, User.email, User.full_name)
        .outerjoin(User, User.id == AuditLog.user_id)
        .where(AuditLog.company_id == company_user.company_id)
        .order_by(AuditLog.id.desc())
        .limit(limit)
    )

    if document_id is not None:
        stmt = stmt.where(AuditLog.entity_name == "document", AuditLog.entity_id == document_id)
    elif entity_name:
        stmt = stmt.where(AuditLog.entity_name == entity_name)

    if action_code:
        stmt = stmt.where(AuditLog.action_code == action_code)
    if user_id is not None:
        stmt = stmt.where(AuditLog.user_id == user_id)

    rows = db.execute(stmt).all()
    return [
        ActivityLogOut(
            id=audit_log.id,
            user_id=audit_log.user_id,
            user_email=user_email,
            user_name=user_name,
            entity_name=audit_log.entity_name,
            entity_id=audit_log.entity_id,
            action_code=audit_log.action_code,
            before=parse_audit_payload(audit_log.before_json),
            after=parse_audit_payload(audit_log.after_json),
            created_at=audit_log.created_at,
        )
        for audit_log, user_email, user_name in rows
    ]
