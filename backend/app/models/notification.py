from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.db_types import ID_TYPE, LONG_TEXT_TYPE


class NotificationEvent(Base):
    __tablename__ = "notification_events"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("companies.id"))
    document_id: Mapped[int | None] = mapped_column(
        ID_TYPE, ForeignKey("documents.id"), nullable=True
    )
    notification_type_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("notification_types.id"))
    recipient_email: Mapped[str] = mapped_column(String(255))
    status_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("notification_statuses.id"), index=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(LONG_TEXT_TYPE, nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    company_id: Mapped[int | None] = mapped_column(
        ID_TYPE, ForeignKey("companies.id"), nullable=True, index=True
    )
    user_id: Mapped[int | None] = mapped_column(ID_TYPE, ForeignKey("users.id"), nullable=True)
    entity_name: Mapped[str] = mapped_column(String(100))
    entity_id: Mapped[int] = mapped_column(ID_TYPE)
    action_code: Mapped[str] = mapped_column(String(100))
    before_json: Mapped[str | None] = mapped_column(LONG_TEXT_TYPE, nullable=True)
    after_json: Mapped[str | None] = mapped_column(LONG_TEXT_TYPE, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
