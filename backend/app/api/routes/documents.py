import json
import mimetypes
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_company_user, get_current_user
from app.models.all_models import (
    AccountingExportRun,
    AccountingEntry,
    AccountingEntryLine,
    ARAPMovement,
    AuditLog,
    ChartAccount,
    CompanyUser,
    Counterparty,
    CounterpartyType,
    Currency,
    Document,
    DocumentFile,
    DocumentPage,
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
    AccountingExportOut,
    AccountingEntryOut,
    AccountingEntryLineOut,
    DocumentDetailOut,
    DocumentExtractionSchema,
    DocumentFileOut,
    DocumentListItem,
    DocumentReviewRequest,
    ReviewTaskOut,
)
from app.services.audit import parse_audit_payload, record_audit_log
from app.services.accounting import AccountingIntegrationError, auto_export_document_if_enabled, export_document_to_accounting
from app.services.document_flow import (
    counterparty_type_code_for_flow,
    infer_business_flow,
    merge_counterparty_type_code,
    movement_direction_code_for_flow,
    normalize_business_flow,
)
from app.services.journal import build_document_accounting_entry
from app.services.reference_data import build_code_map, get_reference, get_reference_id
from app.services.extraction import DuplicateDocumentError
from app.services.storage import resolve_storage_path, save_upload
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


def _load_latest_extraction(document_id: int, db: Session) -> tuple[ExtractionRun | None, DocumentExtractionSchema | None]:
    extraction_run = db.scalar(
        select(ExtractionRun).where(ExtractionRun.document_id == document_id).order_by(ExtractionRun.id.desc())
    )
    if not extraction_run or not extraction_run.normalized_output_json:
        return extraction_run, None
    try:
        extraction = DocumentExtractionSchema.model_validate_json(extraction_run.normalized_output_json)
    except Exception:
        return extraction_run, None
    extraction.business_flow = normalize_business_flow(extraction.business_flow)
    return extraction_run, extraction


def _sync_counterparty_type_for_flow(
    db: Session,
    counterparty: Counterparty | None,
    business_flow: str,
) -> None:
    if not counterparty:
        return
    desired_type_code = counterparty_type_code_for_flow(business_flow)
    current_type_code = build_code_map(db, CounterpartyType).get(counterparty.counterparty_type_id)
    merged_type_code = merge_counterparty_type_code(current_type_code, desired_type_code)
    if merged_type_code != current_type_code:
        counterparty.counterparty_type_id = get_reference_id(db, CounterpartyType, merged_type_code)


def _resolve_document_business_flow(
    document: Document,
    db: Session,
    payload_flow: str | None = None,
) -> tuple[str, ExtractionRun | None, DocumentExtractionSchema | None]:
    extraction_run, extraction = _load_latest_extraction(document.id, db)
    counterparty_type = None
    if document.counterparty_id:
        counterparty = db.get(Counterparty, document.counterparty_id)
        if counterparty:
            counterparty_type = build_code_map(db, CounterpartyType).get(counterparty.counterparty_type_id)
    business_flow = (
        normalize_business_flow(payload_flow)
        if payload_flow
        else infer_business_flow(
            extraction=extraction,
            counterparty_type=counterparty_type,
            document_type=build_code_map(db, DocumentType).get(document.document_type_id, "receipt"),
        )
    )
    return business_flow, extraction_run, extraction


def _translate_warning(message: str) -> str:
    translations = {
        "Subtotal inferred from grand total and VAT.": "Ara toplam, genel toplam ve KDV kullanılarak hesaplandı.",
        "Subtotal corrected using grand total and VAT.": "Ara toplam, genel toplam ve KDV kullanılarak düzeltildi.",
        "Duplicate document detected.": "Bu belge daha önce sisteme yüklendi.",
    }
    return translations.get(message, message)


def _serialize_document_file(item: DocumentFile) -> DocumentFileOut:
    return DocumentFileOut(
        id=item.id,
        original_filename=item.original_filename,
        storage_path=item.storage_path,
        mime_type=item.mime_type,
        file_size=item.file_size,
    )


def _serialize_export_run(item: AccountingExportRun) -> AccountingExportOut:
    return AccountingExportOut(
        id=item.id,
        provider_name=item.provider_name,
        status=item.status,
        external_reference=item.external_reference,
        error_message=item.error_message,
        exported_at=item.exported_at,
        created_at=item.created_at,
        request_payload=parse_audit_payload(item.request_payload_json),
        response_payload=parse_audit_payload(item.response_payload_json),
    )


def _serialize_accounting_entry(item: AccountingEntry | None, db: Session) -> AccountingEntryOut | None:
    if not item:
        return None
    account_rows = {
        row.id: row
        for row in db.scalars(
            select(ChartAccount).where(
                ChartAccount.id.in_([line.account_id for line in item.lines] or [-1])
            )
        ).all()
    }
    return AccountingEntryOut(
        id=item.id,
        status=item.status,
        entry_date=item.entry_date,
        description=item.description,
        total_debit=item.total_debit,
        total_credit=item.total_credit,
        is_balanced=item.total_debit == item.total_credit,
        lines=[
            AccountingEntryLineOut(
                id=line.id,
                line_no=line.line_no,
                account_code=account_rows[line.account_id].code,
                account_name=account_rows[line.account_id].name,
                description=line.description,
                debit=line.debit,
                credit=line.credit,
            )
            for line in sorted(item.lines, key=lambda row: row.line_no)
            if line.account_id in account_rows
        ],
    )


def _get_document_or_404(document_id: int, company_id: int, db: Session) -> Document:
    document = db.get(Document, document_id)
    if not document or document.company_id != company_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Belge bulunamadı")
    return document


def _get_document_file_or_404(document_id: int, file_id: int, company_id: int, db: Session) -> DocumentFile:
    _get_document_or_404(document_id, company_id, db)
    document_file = db.scalar(
        select(DocumentFile).where(DocumentFile.document_id == document_id, DocumentFile.id == file_id)
    )
    if not document_file:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dosya bulunamadı")
    return document_file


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
        company_id=company_user.company_id,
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
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Belge bulunamadı")

    record_audit_log(
        db,
        user_id=company_user.user_id,
        company_id=company_user.company_id,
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
    search: str | None = Query(default=None),
    document_status: str | None = Query(default=None),
    document_type: str | None = Query(default=None),
    account_code: str | None = Query(default=None),
    limit: int | None = Query(default=None, ge=1, le=50),
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> list[DocumentListItem]:
    statuses = build_code_map(db, DocumentStatus)
    types = build_code_map(db, DocumentType)
    currencies = build_code_map(db, Currency)
    stmt = (
        select(Document)
        .outerjoin(Counterparty, Counterparty.id == Document.counterparty_id)
        .where(Document.company_id == company_user.company_id)
    )

    if document_status:
        try:
            stmt = stmt.where(
                Document.document_status_id == get_reference_id(db, DocumentStatus, document_status)
            )
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if document_type:
        try:
            stmt = stmt.where(Document.document_type_id == get_reference_id(db, DocumentType, document_type))
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    normalized_account_code = (account_code or "").strip()
    if normalized_account_code:
        stmt = (
            stmt.join(AccountingEntry, AccountingEntry.document_id == Document.id)
            .join(AccountingEntryLine, AccountingEntryLine.entry_id == AccountingEntry.id)
            .join(ChartAccount, ChartAccount.id == AccountingEntryLine.account_id)
            .where(ChartAccount.code.like(f"{normalized_account_code}%"))
            .distinct()
        )

    normalized_search = (search or "").strip().lower()
    if normalized_search:
        pattern = f"%{normalized_search}%"
        stmt = stmt.where(
            or_(
                func.lower(func.coalesce(Document.document_number, "")).like(pattern),
                func.lower(func.coalesce(Counterparty.legal_name, "")).like(pattern),
            )
        )

    ordered_stmt = stmt.order_by(Document.created_at.desc())
    if limit is not None:
        ordered_stmt = ordered_stmt.limit(limit)

    rows = db.scalars(ordered_stmt).all()
    document_ids = [item.id for item in rows]
    counterparties = {
        item.id: item.legal_name
        for item in db.scalars(
            select(Counterparty).where(Counterparty.company_id == company_user.company_id)
        ).all()
    }
    account_codes_by_document: dict[int, list[str]] = {document_id: [] for document_id in document_ids}
    if document_ids:
        account_rows = db.execute(
            select(AccountingEntry.document_id, ChartAccount.code)
            .join(AccountingEntryLine, AccountingEntryLine.entry_id == AccountingEntry.id)
            .join(ChartAccount, ChartAccount.id == AccountingEntryLine.account_id)
            .where(AccountingEntry.document_id.in_(document_ids))
            .order_by(ChartAccount.code.asc())
        ).all()
        for document_id, code in account_rows:
            if code not in account_codes_by_document[document_id]:
                account_codes_by_document[document_id].append(code)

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
            account_codes=account_codes_by_document.get(item.id, []),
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
    document = _get_document_or_404(document_id, company_user.company_id, db)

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
    extraction_run, extraction = _load_latest_extraction(document.id, db)
    warnings: list[str] = []
    if extraction:
        extraction.currency = _display_currency(extraction.currency)
        extraction.warnings = [_translate_warning(item) for item in extraction.warnings]
        warnings = extraction.warnings
    review_tasks = db.scalars(
        select(ReviewTask).where(ReviewTask.document_id == document.id).order_by(ReviewTask.id.desc())
    ).all()
    export_runs = db.scalars(
        select(AccountingExportRun)
        .where(AccountingExportRun.document_id == document.id)
        .order_by(AccountingExportRun.id.desc())
    ).all()
    accounting_entry = db.scalar(
        select(AccountingEntry)
        .where(AccountingEntry.document_id == document.id)
        .order_by(AccountingEntry.id.desc())
    )
    audit_rows = db.execute(
        select(AuditLog, User.email, User.full_name)
        .outerjoin(User, User.id == AuditLog.user_id)
        .where(
            AuditLog.company_id == document.company_id,
            AuditLog.entity_name == "document",
            AuditLog.entity_id == document.id,
        )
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
        if audit_log.action_code == "process_document":
            break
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
        files=[_serialize_document_file(item) for item in files],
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
        exports=[_serialize_export_run(item) for item in export_runs],
        accounting_entry=_serialize_accounting_entry(accounting_entry, db),
    )


@router.get("/{document_id}/preview")
def get_document_preview(
    document_id: int,
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    document = _get_document_or_404(document_id, company_user.company_id, db)
    preview_page = db.scalar(
        select(DocumentPage)
        .where(DocumentPage.document_id == document.id, DocumentPage.preview_image_path.is_not(None))
        .order_by(DocumentPage.page_no.asc())
    )
    if preview_page and preview_page.preview_image_path:
        try:
            resolved_path = resolve_storage_path(preview_page.preview_image_path)
            media_type = mimetypes.guess_type(str(resolved_path))[0] or "image/png"
            return FileResponse(
                path=resolved_path,
                media_type=media_type,
                filename=resolved_path.name,
                content_disposition_type="inline",
            )
        except (FileNotFoundError, ValueError):
            pass

    document_file = db.scalar(select(DocumentFile).where(DocumentFile.document_id == document.id).order_by(DocumentFile.id.asc()))
    if not document_file:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dosya bulunamadı")
    try:
        resolved_path = resolve_storage_path(document_file.storage_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return FileResponse(
        path=resolved_path,
        media_type=document_file.mime_type,
        filename=document_file.original_filename,
        content_disposition_type="inline",
    )


@router.get("/{document_id}/files/{file_id}")
def get_document_file(
    document_id: int,
    file_id: int,
    disposition: str = Query(default="inline", pattern="^(inline|attachment)$"),
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    document_file = _get_document_file_or_404(document_id, file_id, company_user.company_id, db)
    try:
        resolved_path = resolve_storage_path(document_file.storage_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return FileResponse(
        path=resolved_path,
        media_type=document_file.mime_type,
        filename=document_file.original_filename,
        content_disposition_type=disposition,
    )


@router.post("/{document_id}/reprocess", response_model=MessageResponse)
def reprocess_document(
    document_id: int,
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    document = db.get(Document, document_id)
    if not document or document.company_id != company_user.company_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Belge bulunamadı")

    record_audit_log(
        db,
        user_id=company_user.user_id,
        company_id=company_user.company_id,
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
    return MessageResponse(message="Belge yeniden işleme alındı")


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
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Belge bulunamadı")

    open_review_status_id = get_reference_id(db, ReviewStatus, "open")
    resolved_review_status_id = get_reference_id(db, ReviewStatus, "resolved")
    open_review = db.scalar(
        select(ReviewTask)
        .where(ReviewTask.document_id == document.id, ReviewTask.status_id == open_review_status_id)
        .order_by(ReviewTask.id.desc())
    )
    approved_status = _get_reference(db, DocumentStatus, "approved")
    rejected_status = _get_reference(db, DocumentStatus, "rejected")
    extraction_run, extraction = _load_latest_extraction(document.id, db)

    before = {
        "business_flow": extraction.business_flow if extraction else None,
        "document_type": build_code_map(db, DocumentType).get(document.document_type_id, "receipt"),
        "issue_date": document.issue_date.isoformat() if document.issue_date else None,
        "document_number": document.document_number,
        "subtotal": str(document.subtotal) if document.subtotal is not None else None,
        "vat_total": str(document.vat_total) if document.vat_total is not None else None,
        "grand_total": str(document.grand_total) if document.grand_total is not None else None,
    }

    if payload.document_type in {"receipt", "invoice", "delivery_note"}:
        document.document_type_id = get_reference_id(db, DocumentType, payload.document_type)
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

    business_flow, extraction_run, extraction = _resolve_document_business_flow(
        document,
        db,
        payload.business_flow,
    )
    if extraction and extraction_run:
        extraction.business_flow = business_flow
        if payload.document_type in {"receipt", "invoice", "delivery_note"}:
            extraction.document_type = payload.document_type
        extraction_run.normalized_output_json = extraction.model_dump_json()

    counterparty = db.get(Counterparty, document.counterparty_id) if document.counterparty_id else None
    _sync_counterparty_type_for_flow(db, counterparty, business_flow)

    if payload.action in {"approve", "correct_and_approve"}:
        document.document_status_id = approved_status.id
        document.approved_at = datetime.now(UTC)
        if document.counterparty_id and document.grand_total:
            unpaid = _get_reference(db, PaymentStatus, "unpaid")
            direction = _get_reference(
                db,
                MovementDirection,
                movement_direction_code_for_flow(business_flow),
            )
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
            build_document_accounting_entry(db, document, business_flow=business_flow)
            auto_export_document_if_enabled(db, document.id, user_id=current_user.id)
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
        company_id=company_user.company_id,
        entity_name="document",
        entity_id=document.id,
        action_code=f"review_{payload.action}",
        before=before,
        after=payload.model_dump(mode="json"),
    )
    db.commit()
    return MessageResponse(message="İnceleme kaydedildi")


@router.post("/{document_id}/export", response_model=AccountingExportOut)
def export_approved_document(
    document_id: int,
    company_user: CompanyUser = Depends(get_current_company_user),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AccountingExportOut:
    _get_document_or_404(document_id, company_user.company_id, db)
    try:
        export_run = export_document_to_accounting(db, document_id, user_id=current_user.id, force=True)
    except AccountingIntegrationError as exc:
        message = str(exc)
        status_code = status.HTTP_409_CONFLICT if "Sadece onaylı" in message else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=status_code, detail=message) from exc

    db.commit()
    db.refresh(export_run)
    return _serialize_export_run(export_run)
