from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.db_types import ID_TYPE, LONG_TEXT_TYPE
from app.models.mixins import TimestampMixin


class AccountingExportRun(TimestampMixin, Base):
    __tablename__ = "accounting_export_runs"
    __table_args__ = (
        Index("ix_accounting_export_runs_document", "document_id"),
        Index("ix_accounting_export_runs_status", "status"),
    )

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("companies.id"))
    document_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("documents.id"))
    provider_name: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(30))
    request_payload_json: Mapped[str | None] = mapped_column(LONG_TEXT_TYPE, nullable=True)
    response_payload_json: Mapped[str | None] = mapped_column(LONG_TEXT_TYPE, nullable=True)
    external_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    error_message: Mapped[str | None] = mapped_column(LONG_TEXT_TYPE, nullable=True)
    exported_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
