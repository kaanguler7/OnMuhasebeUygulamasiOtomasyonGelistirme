import json
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models.notification import AuditLog


def _serialize_audit_payload(payload: Any) -> str | None:
    if payload is None:
        return None
    if isinstance(payload, str):
        return payload
    return json.dumps(payload, ensure_ascii=False, default=str)


def record_audit_log(
    db: Session,
    *,
    entity_name: str,
    entity_id: int,
    action_code: str,
    company_id: int | None = None,
    user_id: int | None = None,
    before: Any = None,
    after: Any = None,
) -> AuditLog:
    entry = AuditLog(
        company_id=company_id,
        user_id=user_id,
        entity_name=entity_name,
        entity_id=entity_id,
        action_code=action_code,
        before_json=_serialize_audit_payload(before),
        after_json=_serialize_audit_payload(after),
        created_at=datetime.now(UTC),
    )
    db.add(entry)
    db.flush()
    return entry


def parse_audit_payload(payload: str | None) -> Any:
    if not payload:
        return None
    try:
        return json.loads(payload)
    except json.JSONDecodeError:
        return payload
