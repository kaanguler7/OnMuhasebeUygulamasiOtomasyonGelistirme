import json
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.all_models import (
    ARAPMovement,
    Counterparty,
    CounterpartyType,
    Currency,
    Document,
    DocumentFile,
    DocumentLineItem,
    DocumentPage,
    DocumentStatus,
    DocumentType,
    ExtractionRun,
    JobStatus,
    MovementDirection,
    OCRPageResult,
    OCRRun,
    PaymentStatus,
    ReviewReasonCode,
    ReviewStatus,
    ReviewTask,
)
from app.services.audit import record_audit_log
from app.services.llm import get_llm_provider
from app.services.mailer import emit_notification
from app.services.ocr import get_ocr_provider, serialize_structured_ocr
from app.services.reference_data import get_reference_id


class DuplicateDocumentError(ValueError):
    def __init__(self, existing_document_id: int):
        self.existing_document_id = existing_document_id
        super().__init__(
            "Bu belge daha once sisteme yuklendi. Vergi no, tarih, toplam ve belge no bilgileri eslesiyor."
        )


def _find_or_create_counterparty(
    db: Session, company_id: int, seller_name: str | None, seller_tax_id: str | None
) -> Counterparty | None:
    if not seller_name and not seller_tax_id:
        return None

    query = select(Counterparty).where(Counterparty.company_id == company_id)
    if seller_tax_id:
        counterparty = db.scalar(query.where(Counterparty.tax_id == seller_tax_id))
        if counterparty:
            return counterparty

    if seller_name:
        counterparty = db.scalar(
            query.where(func.lower(Counterparty.legal_name) == seller_name.lower())
        )
        if counterparty:
            return counterparty

    counterparty = Counterparty(
        company_id=company_id,
        counterparty_type_id=get_reference_id(db, CounterpartyType, "vendor"),
        legal_name=seller_name or "Tanimsiz Cari",
        tax_id=seller_tax_id,
    )
    db.add(counterparty)
    db.flush()
    return counterparty


def _compute_fingerprint(
    seller_tax_id: str | None,
    issue_date: str | None,
    grand_total: Decimal | None,
    document_number: str | None,
) -> str | None:
    parts = [seller_tax_id or "", issue_date or "", str(grand_total or ""), document_number or ""]
    fingerprint = "|".join(part.strip().lower() for part in parts)
    return fingerprint if fingerprint.replace("|", "") else None


def _review_reason_code(extraction) -> str | None:
    if extraction.confidence_score < Decimal("0.80"):
        return "low_confidence"
    if not extraction.issue_date or not extraction.grand_total:
        return "missing_core_fields"
    if extraction.subtotal and extraction.vat_total and extraction.grand_total:
        if extraction.subtotal + extraction.vat_total != extraction.grand_total:
            return "vat_total_mismatch"
    return None


def _normalize_currency_code(raw_currency: str | None) -> str | None:
    _ = raw_currency
    return "TL"


def _normalize_extraction(extraction) -> None:
    normalized_currency = _normalize_currency_code(extraction.currency)
    if normalized_currency and extraction.currency != normalized_currency:
        extraction.currency = normalized_currency

    if extraction.grand_total is not None and extraction.vat_total is not None:
        inferred_subtotal = extraction.grand_total - extraction.vat_total
        if extraction.subtotal is None:
            extraction.subtotal = inferred_subtotal
            extraction.warnings.append("Ara toplam, genel toplam ve KDV kullanilarak hesaplandi.")
        elif extraction.subtotal == extraction.grand_total and extraction.vat_total > 0:
            extraction.subtotal = inferred_subtotal
            extraction.warnings.append("Ara toplam, genel toplam ve KDV kullanilarak duzeltildi.")


def process_document(db: Session, document_id: int) -> dict:
    document = db.get(Document, document_id)
    if not document:
        raise ValueError("Document not found")

    document_file = db.scalar(select(DocumentFile).where(DocumentFile.document_id == document.id))
    if not document_file:
        raise ValueError("Document file not found")

    processing_status_id = get_reference_id(db, DocumentStatus, "processing")
    review_status_id = get_reference_id(db, DocumentStatus, "needs_review")
    approved_status_id = get_reference_id(db, DocumentStatus, "approved")
    rejected_status_id = get_reference_id(db, DocumentStatus, "rejected")
    failed_status_id = get_reference_id(db, DocumentStatus, "failed")
    processing_job_status_id = get_reference_id(db, JobStatus, "processing")
    completed_job_status_id = get_reference_id(db, JobStatus, "completed")
    failed_job_status_id = get_reference_id(db, JobStatus, "failed")
    open_review_status_id = get_reference_id(db, ReviewStatus, "open")
    unpaid_payment_status_id = get_reference_id(db, PaymentStatus, "unpaid")
    debit_direction_id = get_reference_id(db, MovementDirection, "debit")
    default_currency_id = get_reference_id(db, Currency, "TRY")

    document.document_status_id = processing_status_id

    ocr_provider = get_ocr_provider()
    llm_provider = get_llm_provider()
    started_at = datetime.now(UTC)

    ocr_run = OCRRun(
        document_id=document.id,
        provider_name=ocr_provider.provider_name,
        status_id=processing_job_status_id,
        started_at=started_at,
    )
    db.add(ocr_run)
    db.flush()

    extraction_run = ExtractionRun(
        document_id=document.id,
        llm_provider=llm_provider.provider_name,
        model_name=llm_provider.model_name,
        status_id=processing_job_status_id,
        started_at=started_at,
        schema_version="1.0",
    )
    db.add(extraction_run)
    db.flush()

    try:
        ocr_payload = ocr_provider.extract(document_file.storage_path)
        page = db.scalar(
            select(DocumentPage).where(
                DocumentPage.document_id == document.id,
                DocumentPage.page_no == 1,
            )
        )
        if not page:
            page = DocumentPage(document_id=document.id, page_no=1)
            db.add(page)
            db.flush()

        db.add(
            OCRPageResult(
                ocr_run_id=ocr_run.id,
                document_page_id=page.id,
                plain_text=ocr_payload["plain_text"],
                structured_json=serialize_structured_ocr(ocr_payload["structured"]),
            )
        )
        ocr_run.status_id = completed_job_status_id
        ocr_run.finished_at = datetime.now(UTC)
        ocr_run.avg_confidence = ocr_payload["avg_confidence"]
        ocr_run.raw_summary_json = serialize_structured_ocr(ocr_payload["structured"])

        extraction, raw_response = llm_provider.extract(ocr_payload["plain_text"])
        _normalize_extraction(extraction)
        extraction_run.status_id = completed_job_status_id
        extraction_run.finished_at = datetime.now(UTC)
        extraction_run.raw_response_json = json.dumps(raw_response, ensure_ascii=False, default=str)

        document_type_code = (
            extraction.document_type
            if extraction.document_type in {"receipt", "invoice", "delivery_note"}
            else "receipt"
        )
        document.document_type_id = get_reference_id(db, DocumentType, document_type_code)
        document.currency_id = default_currency_id
        document.issue_date = extraction.issue_date
        document.document_number = extraction.document_number
        document.subtotal = extraction.subtotal
        document.vat_total = extraction.vat_total
        document.grand_total = extraction.grand_total
        document.payment_due_date = extraction.due_date
        document.confidence_score = extraction.confidence_score
        candidate_fingerprint = _compute_fingerprint(
            extraction.seller_tax_id,
            extraction.issue_date.isoformat() if extraction.issue_date else None,
            extraction.grand_total,
            extraction.document_number,
        )
        document.fingerprint = candidate_fingerprint

        existing_duplicate = None
        if candidate_fingerprint:
            existing_duplicate = db.scalar(
                select(Document).where(
                    Document.company_id == document.company_id,
                    Document.fingerprint == candidate_fingerprint,
                    Document.id != document.id,
                )
            )
        if existing_duplicate:
            document.fingerprint = None
            document.document_status_id = rejected_status_id
            extraction.warnings.append("Bu belge daha once sisteme yuklendi.")
            extraction_run.normalized_output_json = extraction.model_dump_json()
            record_audit_log(
                db,
                entity_name="document",
                entity_id=document.id,
                action_code="duplicate_document_rejected",
                after={
                    "existing_document_id": existing_duplicate.id,
                    "fingerprint": candidate_fingerprint,
                    "seller_tax_id": extraction.seller_tax_id,
                    "issue_date": extraction.issue_date.isoformat() if extraction.issue_date else None,
                    "grand_total": str(extraction.grand_total) if extraction.grand_total is not None else None,
                    "document_number": extraction.document_number,
                },
            )
            db.commit()
            raise DuplicateDocumentError(existing_duplicate.id)

        counterparty = _find_or_create_counterparty(
            db,
            company_id=document.company_id,
            seller_name=extraction.seller_name,
            seller_tax_id=extraction.seller_tax_id,
        )
        document.counterparty_id = counterparty.id if counterparty else None

        db.query(DocumentLineItem).filter(DocumentLineItem.document_id == document.id).delete()
        for index, item in enumerate(extraction.line_items, start=1):
            db.add(
                DocumentLineItem(
                    document_id=document.id,
                    line_no=index,
                    description=item.description,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    vat_rate=item.vat_rate,
                    line_total=item.line_total,
                )
            )

        reason_code = _review_reason_code(extraction)
        if reason_code:
            document.document_status_id = review_status_id
            db.add(
                ReviewTask(
                    document_id=document.id,
                    assigned_user_id=None,
                    status_id=open_review_status_id,
                    reason_code_id=get_reference_id(db, ReviewReasonCode, reason_code),
                    created_at=datetime.now(UTC),
                )
            )
            emit_notification(
                db,
                company_id=document.company_id,
                notification_code="needs_review",
                recipient_email="operator@example.com",
                subject="Belge manuel inceleme bekliyor",
                body=f"Belge #{document.id} review reason: {reason_code}",
                document_id=document.id,
            )
        else:
            document.document_status_id = approved_status_id
            document.approved_at = datetime.now(UTC)
            if counterparty and extraction.grand_total:
                db.add(
                    ARAPMovement(
                        company_id=document.company_id,
                        counterparty_id=counterparty.id,
                        source_document_id=document.id,
                        direction_id=debit_direction_id,
                        currency_id=document.currency_id,
                        amount=extraction.grand_total,
                        due_date=extraction.due_date,
                        payment_status_id=unpaid_payment_status_id,
                    )
                )

        extraction_run.normalized_output_json = extraction.model_dump_json()

        record_audit_log(
            db,
            entity_name="document",
            entity_id=document.id,
            action_code="process_document",
            after=extraction.model_dump(mode="json"),
        )
        db.commit()
        return {"status": "completed", "document_id": document.id}
    except DuplicateDocumentError:
        raise
    except Exception as exc:
        db.rollback()
        document = db.get(Document, document_id)
        if document:
            document.document_status_id = failed_status_id
            ocr_run = db.get(OCRRun, ocr_run.id)
            if ocr_run:
                ocr_run.status_id = failed_job_status_id
            extraction_run = db.get(ExtractionRun, extraction_run.id)
            if extraction_run:
                extraction_run.status_id = failed_job_status_id
            record_audit_log(
                db,
                entity_name="document",
                entity_id=document.id,
                action_code="process_failed",
                after={
                    "error": str(exc),
                    "ocr_provider": getattr(ocr_provider, "provider_name", None),
                    "llm_provider": getattr(llm_provider, "provider_name", None),
                },
            )
            db.commit()
            emit_notification(
                db,
                company_id=document.company_id,
                notification_code="processing_failed",
                recipient_email="admin@example.com",
                subject="Belge isleme basarisiz",
                body=f"Belge #{document.id} hata: {exc}",
                document_id=document.id,
            )
            db.commit()
        raise
