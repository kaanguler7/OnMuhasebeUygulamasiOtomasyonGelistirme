from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.schemas.activity import ActivityLogOut, NotificationEventOut


class LineItemSchema(BaseModel):
    description: str
    quantity: Decimal | None = None
    unit_price: Decimal | None = None
    vat_rate: Decimal | None = None
    line_total: Decimal | None = None


class AccountingEntryLineOut(BaseModel):
    id: int
    line_no: int
    account_code: str
    account_name: str
    description: str
    debit: Decimal
    credit: Decimal


class AccountingEntryOut(BaseModel):
    id: int
    status: str
    entry_date: date | None
    description: str | None
    total_debit: Decimal
    total_credit: Decimal
    is_balanced: bool
    lines: list[AccountingEntryLineOut] = Field(default_factory=list)


class ConfidenceComponentSchema(BaseModel):
    code: str
    label: str
    score: Decimal = Decimal("0.00")
    weight: Decimal = Decimal("0.00")
    weighted_score: Decimal = Decimal("0.00")
    status: str = "unknown"
    summary: str


class ConfidenceBreakdownSchema(BaseModel):
    final_score: Decimal = Decimal("0.00")
    review_threshold: Decimal = Decimal("0.80")
    recommendation: str = "needs_review"
    summary: str | None = None
    components: list[ConfidenceComponentSchema] = Field(default_factory=list)


class DocumentExtractionSchema(BaseModel):
    document_type: str = "receipt"
    business_flow: str = "expense"
    issue_date: date | None = None
    document_number: str | None = None
    seller_name: str | None = None
    seller_tax_id: str | None = None
    counterparty_name: str | None = None
    counterparty_tax_id: str | None = None
    currency: str = "TRY"
    subtotal: Decimal | None = None
    vat_total: Decimal | None = None
    grand_total: Decimal | None = None
    payment_method: str | None = None
    due_date: date | None = None
    notes: str | None = None
    line_items: list[LineItemSchema] = Field(default_factory=list)
    confidence_score: Decimal = Decimal("0.00")
    confidence_breakdown: ConfidenceBreakdownSchema | None = None
    warnings: list[str] = Field(default_factory=list)

    @field_validator("issue_date", "due_date", mode="before")
    @classmethod
    def normalize_empty_date(cls, value):
        if isinstance(value, str) and value.strip().lower() in {"", "null", "none", "n/a", "-"}:
            return None
        return value


class DocumentListItem(BaseModel):
    id: int
    document_type: str
    document_status: str
    issue_date: date | None
    document_number: str | None
    counterparty_name: str | None
    grand_total: Decimal | None
    currency: str
    confidence_score: Decimal | None
    account_codes: list[str] = Field(default_factory=list)
    created_at: datetime


class DocumentFileOut(BaseModel):
    id: int
    original_filename: str
    storage_path: str
    mime_type: str
    file_size: int


class ReviewTaskOut(BaseModel):
    id: int
    status: str
    reason_code: str
    created_at: datetime
    resolved_at: datetime | None = None


class AccountingExportOut(BaseModel):
    id: int
    provider_name: str
    status: str
    external_reference: str | None = None
    error_message: str | None = None
    exported_at: datetime | None = None
    created_at: datetime
    request_payload: dict | None = None
    response_payload: dict | None = None


class DocumentDetailOut(BaseModel):
    id: int
    document_type: str
    document_status: str
    issue_date: date | None
    document_number: str | None
    currency: str
    subtotal: Decimal | None
    vat_total: Decimal | None
    grand_total: Decimal | None
    payment_due_date: date | None
    confidence_score: Decimal | None
    fingerprint: str | None
    counterparty_id: int | None
    counterparty_name: str | None
    files: list[DocumentFileOut]
    ocr_text: str | None
    extraction: DocumentExtractionSchema | None
    review_tasks: list[ReviewTaskOut]
    latest_error: str | None = None
    audit_logs: list[ActivityLogOut] = Field(default_factory=list)
    notifications: list[NotificationEventOut] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    exports: list[AccountingExportOut] = Field(default_factory=list)
    accounting_entry: AccountingEntryOut | None = None


class DocumentReviewRequest(BaseModel):
    action: str = Field(pattern="^(approve|reject|correct_and_approve|send_back)$")
    business_flow: str | None = Field(default=None, pattern="^(income|expense)$")
    document_type: str | None = None
    issue_date: date | None = None
    document_number: str | None = None
    seller_name: str | None = None
    seller_tax_id: str | None = None
    subtotal: Decimal | None = None
    vat_total: Decimal | None = None
    grand_total: Decimal | None = None
    notes: str | None = None

    @field_validator("issue_date", mode="before")
    @classmethod
    def normalize_empty_issue_date(cls, value):
        if isinstance(value, str) and value.strip().lower() in {"", "null", "none", "n/a", "-"}:
            return None
        return value


class JobStatusOut(BaseModel):
    document_id: int
    document_status: str
    ocr_status: str | None
    extraction_status: str | None
    review_status: str | None
    last_error: str | None = None
