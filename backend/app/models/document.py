from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Index, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.db_types import ID_TYPE, LONG_TEXT_TYPE
from app.models.mixins import TimestampMixin


class Document(TimestampMixin, Base):
    __tablename__ = "documents"
    __table_args__ = (
        UniqueConstraint("company_id", "fingerprint", name="uq_documents_company_fingerprint"),
        Index("ix_documents_status_issue_date", "document_status_id", "issue_date"),
        Index("ix_documents_counterparty", "counterparty_id"),
    )

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("companies.id"))
    counterparty_id: Mapped[int | None] = mapped_column(
        ID_TYPE, ForeignKey("counterparties.id"), nullable=True
    )
    document_type_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("document_types.id"))
    document_status_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("document_statuses.id"))
    issue_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    document_number: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    currency_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("currencies.id"))
    subtotal: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    vat_total: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    grand_total: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    payment_due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    fingerprint: Mapped[str | None] = mapped_column(String(255), nullable=True)
    confidence_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    files: Mapped[list["DocumentFile"]] = relationship(back_populates="document")
    pages: Mapped[list["DocumentPage"]] = relationship(back_populates="document")
    line_items: Mapped[list["DocumentLineItem"]] = relationship(back_populates="document")
    ocr_runs: Mapped[list["OCRRun"]] = relationship(back_populates="document")
    extraction_runs: Mapped[list["ExtractionRun"]] = relationship(back_populates="document")
    review_tasks: Mapped[list["ReviewTask"]] = relationship(back_populates="document")


class DocumentFile(Base):
    __tablename__ = "document_files"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("documents.id"))
    storage_path: Mapped[str] = mapped_column(String(500))
    original_filename: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(120))
    file_size: Mapped[int] = mapped_column()
    sha256_hash: Mapped[str] = mapped_column(String(64), index=True)

    document: Mapped["Document"] = relationship(back_populates="files")


class DocumentPage(Base):
    __tablename__ = "document_pages"
    __table_args__ = (UniqueConstraint("document_id", "page_no", name="uq_document_pages_page"),)

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("documents.id"))
    page_no: Mapped[int] = mapped_column()
    preview_image_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    width: Mapped[int | None] = mapped_column(nullable=True)
    height: Mapped[int | None] = mapped_column(nullable=True)

    document: Mapped["Document"] = relationship(back_populates="pages")
    ocr_results: Mapped[list["OCRPageResult"]] = relationship(back_populates="document_page")


class OCRRun(Base):
    __tablename__ = "ocr_runs"
    __table_args__ = (Index("ix_ocr_runs_document", "document_id"),)

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("documents.id"))
    provider_name: Mapped[str] = mapped_column(String(100))
    status_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("job_statuses.id"), index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    avg_confidence: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    raw_summary_json: Mapped[str | None] = mapped_column(LONG_TEXT_TYPE, nullable=True)

    document: Mapped["Document"] = relationship(back_populates="ocr_runs")
    page_results: Mapped[list["OCRPageResult"]] = relationship(back_populates="ocr_run")


class OCRPageResult(Base):
    __tablename__ = "ocr_page_results"
    __table_args__ = (
        UniqueConstraint("ocr_run_id", "document_page_id", name="uq_ocr_page_results_page"),
    )

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    ocr_run_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("ocr_runs.id"))
    document_page_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("document_pages.id"))
    plain_text: Mapped[str] = mapped_column(LONG_TEXT_TYPE)
    structured_json: Mapped[str | None] = mapped_column(LONG_TEXT_TYPE, nullable=True)

    ocr_run: Mapped["OCRRun"] = relationship(back_populates="page_results")
    document_page: Mapped["DocumentPage"] = relationship(back_populates="ocr_results")


class ExtractionRun(Base):
    __tablename__ = "extraction_runs"
    __table_args__ = (Index("ix_extraction_runs_document", "document_id"),)

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("documents.id"))
    llm_provider: Mapped[str] = mapped_column(String(100))
    model_name: Mapped[str] = mapped_column(String(100))
    status_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("job_statuses.id"), index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    schema_version: Mapped[str] = mapped_column(String(50))
    raw_response_json: Mapped[str | None] = mapped_column(LONG_TEXT_TYPE, nullable=True)
    normalized_output_json: Mapped[str | None] = mapped_column(LONG_TEXT_TYPE, nullable=True)

    document: Mapped["Document"] = relationship(back_populates="extraction_runs")


class ReviewTask(Base):
    __tablename__ = "review_tasks"
    __table_args__ = (Index("ix_review_tasks_status", "status_id"),)

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("documents.id"))
    assigned_user_id: Mapped[int | None] = mapped_column(
        ID_TYPE, ForeignKey("users.id"), nullable=True
    )
    status_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("review_statuses.id"))
    reason_code_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("review_reason_codes.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    document: Mapped["Document"] = relationship(back_populates="review_tasks")
    actions: Mapped[list["ReviewAction"]] = relationship(back_populates="review_task")


class ReviewAction(Base):
    __tablename__ = "review_actions"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    review_task_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("review_tasks.id"))
    user_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("users.id"))
    action_type_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("review_action_types.id"))
    notes: Mapped[str | None] = mapped_column(LONG_TEXT_TYPE, nullable=True)
    before_json: Mapped[str | None] = mapped_column(LONG_TEXT_TYPE, nullable=True)
    after_json: Mapped[str | None] = mapped_column(LONG_TEXT_TYPE, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    review_task: Mapped["ReviewTask"] = relationship(back_populates="actions")


class DocumentLineItem(Base):
    __tablename__ = "document_line_items"
    __table_args__ = (UniqueConstraint("document_id", "line_no", name="uq_document_line_items_line"),)

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("documents.id"))
    line_no: Mapped[int] = mapped_column()
    description: Mapped[str] = mapped_column(String(255))
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    unit_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    vat_rate: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    line_total: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)

    document: Mapped["Document"] = relationship(back_populates="line_items")
