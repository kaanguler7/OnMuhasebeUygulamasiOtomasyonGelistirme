import json
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_company_user, get_current_user
from app.models.all_models import (
    ARAPMovement,
    AuditLog,
    CompanyUser,
    Counterparty,
    Currency,
    Document,
    DocumentFile,
    DocumentStatus,
    DocumentType,
    ExtractionRun,
    MovementDirection,
    NotificationEvent,
    NotificationStatus,
    NotificationType,
    OCRPageResult,
    OCRRun,
    PaymentStatus,
    ReviewAction,
    ReviewActionType,
    ReviewReasonCode,
    ReviewStatus,
    ReviewTask,
    User,
)
from app.schemas.common import MessageResponse
from app.schemas.document import (
    DocumentDetailOut,
    DocumentExtractionSchema,
    DocumentListItem,
    DocumentReviewRequest,
    ReviewTaskOut,
)
from app.services.audit import parse_audit_payload, record_audit_log
from app.services.reference_data import build_code_map, get_reference, get_reference_id
from app.services.extraction import DuplicateDocumentError
from app.services.storage import save_upload
from app.tasks.document_tasks import dispatch_document_processing


router = APIRouter()


def _get_reference(db: Session, model, code: str):
    try:
        return get_reference(db, model, code)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


def _display_currency(code: str | None) -> str:
    _ = code
    return "TL"


def _translate_warning(message: str) -> str:
    translations = {
        "Subtotal inferred from grand total and VAT.": "Ara toplam, genel toplam ve KDV kullanilarak hesaplandi.",
        "Subtotal corrected using grand total and VAT.": "Ara toplam, genel toplam ve KDV kullanilarak duzeltildi.",
        "Duplicate document detected.": "Bu belge daha once sisteme yuklendi.",
    }
    return translations.get(message, message)


@router.post("/upload", response_model=dict, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    auto_process: bool = True,
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        file_info = await save_upload(file)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    uploaded_status = _get_reference(db, DocumentStatus, "uploaded")
    receipt_type = _get_reference(db, DocumentType, "receipt")
    try_currency = _get_reference(db, Currency, "TRY")

    document = Document(
        company_id=company_user.company_id,
        document_type_id=receipt_type.id,
        document_status_id=uploaded_status.id,
        currency_id=try_currency.id,
    )
    db.add(document)
    db.flush()

    db.add(
        DocumentFile(
            document_id=document.id,
            storage_path=file_info["storage_path"],
            original_filename=file_info["original_filename"],
            mime_type=file_info["mime_type"],
            file_size=file_info["file_size"],
            sha256_hash=file_info["sha256_hash"],
        )
    )
    record_audit_log(
        db,
        user_id=company_user.user_id,
        entity_name="document",
        entity_id=document.id,
        action_code="upload_document",
        after={"filename": file_info["original_filename"]},
    )
    db.commit()

    if not auto_process:
        return {"document_id": document.id, "job": {"status": "uploaded"}}

    try:
        result = dispatch_document_processing(document.id)
        return {"document_id": document.id, "job": result or {"status": "queued"}}
    except DuplicateDocumentError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except Exception as exc:
        return {"document_id": document.id, "job": {"status": "failed", "error": str(exc)}}


@router.post("/{document_id}/scan", response_model=dict)
def scan_document(
    document_id: int,
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> dict:
    document = db.get(Document, document_id)
    if not document or document.company_id != company_user.company_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Belge bulunamadi")

    record_audit_log(
        db,
        user_id=company_user.user_id,
        entity_name="document",
        entity_id=document.id,
        action_code="scan_document",
        after={"document_id": document.id},
    )
    db.commit()

    try:
        result = dispatch_document_processing(document.id)
        return {"document_id": document.id, "job": result or {"status": "queued"}}
    except DuplicateDocumentError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except Exception as exc:
        return {"document_id": document.id, "job": {"status": "failed", "error": str(exc)}}


@router.get("", response_model=list[DocumentListItem])
def list_documents(
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> list[DocumentListItem]:
    rows = db.scalars(
        select(Document).where(Document.company_id == company_user.company_id).order_by(Document.created_at.desc())
    ).all()
    statuses = build_code_map(db, DocumentStatus)
    types = build_code_map(db, DocumentType)
    currencies = build_code_map(db, Currency)
    counterparties = {item.id: item.legal_name for item in db.scalars(select(Counterparty)).all()}

    return [
        DocumentListItem(
            id=item.id,
            document_type=types.get(item.document_type_id, "receipt"),
            document_status=statuses.get(item.document_status_id, "uploaded"),
            issue_date=item.issue_date,
            document_number=item.document_number,
            counterparty_name=counterparties.get(item.counterparty_id),
            grand_total=item.grand_total,
            currency=_display_currency(currencies.get(item.currency_id, "TRY")),
            confidence_score=item.confidence_score,
            created_at=item.created_at,
        )
        for item in rows
    ]


@router.get("/{document_id}", response_model=DocumentDetailOut)
def get_document(
    document_id: int,
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> DocumentDetailOut:
    document = db.get(Document, document_id)
    if not document or document.company_id != company_user.company_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Belge bulunamadi")

    statuses = build_code_map(db, DocumentStatus)
    types = build_code_map(db, DocumentType)
    currencies = build_code_map(db, Currency)
    review_statuses = build_code_map(db, ReviewStatus)
    review_reason_codes = build_code_map(db, ReviewReasonCode)
    notification_types = build_code_map(db, NotificationType)
    notification_statuses = build_code_map(db, NotificationStatus)
    counterparty = db.get(Counterparty, document.counterparty_id) if document.counterparty_id else None
    files = db.scalars(select(DocumentFile).where(DocumentFile.document_id == document.id)).all()
    ocr_page_result = db.scalar(
        select(OCRPageResult)
        .join(OCRRun, OCRRun.id == OCRPageResult.ocr_run_id)
        .where(OCRRun.document_id == document.id)
        .order_by(OCRRun.id.desc())
    )
    extraction_run = db.scalar(
        select(ExtractionRun).where(ExtractionRun.document_id == document.id).order_by(ExtractionRun.id.desc())
    )
    extraction = None
    warnings: list[str] = []
    if extraction_run and extraction_run.normalized_output_json:
        extraction = DocumentExtractionSchema.model_validate_json(extraction_run.normalized_output_json)
        extraction.currency = _display_currency(extraction.currency)
        extraction.warnings = [_translate_warning(item) for item in extraction.warnings]
        warnings = extraction.warnings
    review_tasks = db.scalars(
        select(ReviewTask).where(ReviewTask.document_id == document.id).order_by(ReviewTask.id.desc())
    ).all()
    audit_rows = db.execute(
        select(AuditLog, User.email, User.full_name)
        .outerjoin(User, User.id == AuditLog.user_id)
        .where(AuditLog.entity_name == "document", AuditLog.entity_id == document.id)
        .order_by(AuditLog.id.desc())
        .limit(20)
    ).all()
    notifications = db.scalars(
        select(NotificationEvent)
        .where(NotificationEvent.document_id == document.id)
        .order_by(NotificationEvent.id.desc())
    ).all()
    latest_error = None
    for audit_log, _, _ in audit_rows:
        if audit_log.action_code == "process_failed":
            payload = parse_audit_payload(audit_log.after_json)
            if isinstance(payload, dict) and payload.get("error"):
                latest_error = str(payload["error"])
            elif payload:
                latest_error = str(payload)
            break

    return DocumentDetailOut(
        id=document.id,
        document_type=types.get(document.document_type_id, "receipt"),
        document_status=statuses.get(document.document_status_id, "uploaded"),
        issue_date=document.issue_date,
        document_number=document.document_number,
        currency=_display_currency(currencies.get(document.currency_id, "TRY")),
        subtotal=document.subtotal,
        vat_total=document.vat_total,
        grand_total=document.grand_total,
        payment_due_date=document.payment_due_date,
        confidence_score=document.confidence_score,
        fingerprint=document.fingerprint,
        counterparty_id=document.counterparty_id,
        counterparty_name=counterparty.legal_name if counterparty else None,
        files=[
            {
                "id": item.id,
                "original_filename": item.original_filename,
                "storage_path": item.storage_path,
            }
            for item in files
        ],
        ocr_text=ocr_page_result.plain_text if ocr_page_result else None,
        extraction=extraction,
        review_tasks=[
            ReviewTaskOut(
                id=item.id,
                status=review_statuses.get(item.status_id, "open"),
                reason_code=review_reason_codes.get(item.reason_code_id, "unknown"),
                created_at=item.created_at,
                resolved_at=item.resolved_at,
            )
            for item in review_tasks
        ],
        latest_error=latest_error,
        audit_logs=[
            {
                "id": audit_log.id,
                "user_id": audit_log.user_id,
                "user_email": user_email,
                "user_name": user_name,
                "entity_name": audit_log.entity_name,
                "entity_id": audit_log.entity_id,
                "action_code": audit_log.action_code,
                "before": parse_audit_payload(audit_log.before_json),
                "after": parse_audit_payload(audit_log.after_json),
                "created_at": audit_log.created_at,
            }
            for audit_log, user_email, user_name in audit_rows
        ],
        notifications=[
            {
                "id": item.id,
                "notification_type": notification_types.get(item.notification_type_id, "unknown"),
                "recipient_email": item.recipient_email,
                "status": notification_statuses.get(item.status_id, "unknown"),
                "sent_at": item.sent_at,
                "error_message": item.error_message,
            }
            for item in notifications
        ],
        warnings=warnings,
    )


@router.post("/{document_id}/reprocess", response_model=MessageResponse)
def reprocess_document(
    document_id: int,
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    document = db.get(Document, document_id)
    if not document or document.company_id != company_user.company_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Belge bulunamadi")

    record_audit_log(
        db,
        user_id=company_user.user_id,
        entity_name="document",
        entity_id=document.id,
        action_code="reprocess_document",
        after={"document_id": document.id},
    )
    db.commit()
    try:
        dispatch_document_processing(document.id)
    except DuplicateDocumentError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return MessageResponse(message="Belge yeniden isleme alindi")


@router.patch("/{document_id}/review", response_model=MessageResponse)
def review_document(
    document_id: int,
    payload: DocumentReviewRequest,
    company_user: CompanyUser = Depends(get_current_company_user),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    document = db.get(Document, document_id)
    if not document or document.company_id != company_user.company_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Belge bulunamadi")

    open_review_status_id = get_reference_id(db, ReviewStatus, "open")
    resolved_review_status_id = get_reference_id(db, ReviewStatus, "resolved")
    open_review = db.scalar(
        select(ReviewTask)
        .where(ReviewTask.document_id == document.id, ReviewTask.status_id == open_review_status_id)
        .order_by(ReviewTask.id.desc())
    )
    approved_status = _get_reference(db, DocumentStatus, "approved")
    rejected_status = _get_reference(db, DocumentStatus, "rejected")

    before = {
        "issue_date": document.issue_date.isoformat() if document.issue_date else None,
        "document_number": document.document_number,
        "subtotal": str(document.subtotal) if document.subtotal is not None else None,
        "vat_total": str(document.vat_total) if document.vat_total is not None else None,
        "grand_total": str(document.grand_total) if document.grand_total is not None else None,
    }

    if payload.issue_date:
        document.issue_date = payload.issue_date
    if payload.document_number:
        document.document_number = payload.document_number
    if payload.subtotal is not None:
        document.subtotal = payload.subtotal
    if payload.vat_total is not None:
        document.vat_total = payload.vat_total
    if payload.grand_total is not None:
        document.grand_total = payload.grand_total

    if payload.action in {"approve", "correct_and_approve"}:
        document.document_status_id = approved_status.id
        document.approved_at = datetime.now(UTC)
        if document.counterparty_id and document.grand_total:
            unpaid = _get_reference(db, PaymentStatus, "unpaid")
            direction = _get_reference(db, MovementDirection, "debit")
            exists = db.scalar(
                select(ARAPMovement).where(ARAPMovement.source_document_id == document.id).limit(1)
            )
            if not exists:
                db.add(
                    ARAPMovement(
                        company_id=document.company_id,
                        counterparty_id=document.counterparty_id,
                        source_document_id=document.id,
                        direction_id=direction.id,
                        currency_id=document.currency_id,
                        amount=document.grand_total,
                        due_date=document.payment_due_date,
                        payment_status_id=unpaid.id,
                    )
                )
    elif payload.action == "reject":
        document.document_status_id = rejected_status.id

    if open_review:
        open_review.status_id = resolved_review_status_id
        open_review.resolved_at = datetime.now(UTC)
        db.add(
            ReviewAction(
                review_task_id=open_review.id,
                user_id=current_user.id,
                action_type_id=get_reference_id(db, ReviewActionType, payload.action),
                notes=payload.notes,
                before_json=json.dumps(before, ensure_ascii=False),
                after_json=json.dumps(payload.model_dump(mode="json"), ensure_ascii=False, default=str),
                created_at=datetime.now(UTC),
            )
        )

    record_audit_log(
        db,
        user_id=current_user.id,
        entity_name="document",
        entity_id=document.id,
        action_code=f"review_{payload.action}",
        before=before,
        after=payload.model_dump(mode="json"),
    )
    db.commit()
    return MessageResponse(message="Inceleme kaydedildi")
