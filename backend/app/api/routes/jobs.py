from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_company_user
from app.models.all_models import (
    AuditLog,
    CompanyUser,
    Document,
    DocumentStatus,
    ExtractionRun,
    JobStatus,
    OCRRun,
    ReviewStatus,
    ReviewTask,
)
from app.schemas.document import JobStatusOut
from app.services.audit import parse_audit_payload
from app.services.reference_data import build_code_map


router = APIRouter()


@router.get("/{document_id}", response_model=JobStatusOut)
def get_job_status(
    document_id: int,
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> JobStatusOut:
    document = db.get(Document, document_id)
    if not document or document.company_id != company_user.company_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Belge bulunamadı")

    ocr_run = db.scalar(select(OCRRun).where(OCRRun.document_id == document.id).order_by(OCRRun.id.desc()))
    extraction_run = db.scalar(
        select(ExtractionRun).where(ExtractionRun.document_id == document.id).order_by(ExtractionRun.id.desc())
    )
    review_task = db.scalar(
        select(ReviewTask).where(ReviewTask.document_id == document.id).order_by(ReviewTask.id.desc())
    )
    latest_failure_log = db.scalar(
        select(AuditLog)
        .where(
            AuditLog.company_id == document.company_id,
            AuditLog.entity_name == "document",
            AuditLog.entity_id == document.id,
            AuditLog.action_code == "process_failed",
        )
        .order_by(AuditLog.id.desc())
    )
    latest_success_log = db.scalar(
        select(AuditLog)
        .where(
            AuditLog.company_id == document.company_id,
            AuditLog.entity_name == "document",
            AuditLog.entity_id == document.id,
            AuditLog.action_code == "process_document",
        )
        .order_by(AuditLog.id.desc())
    )
    job_statuses = build_code_map(db, JobStatus)
    document_statuses = build_code_map(db, DocumentStatus)
    review_statuses = build_code_map(db, ReviewStatus)
    last_error = None
    if latest_failure_log and (
        not latest_success_log or latest_failure_log.created_at > latest_success_log.created_at
    ):
        payload = parse_audit_payload(latest_failure_log.after_json)
        if isinstance(payload, dict) and payload.get("error"):
            last_error = str(payload["error"])
        elif payload:
            last_error = str(payload)

    return JobStatusOut(
        document_id=document.id,
        document_status=document_statuses.get(document.document_status_id, "uploaded"),
        ocr_status=job_statuses.get(ocr_run.status_id) if ocr_run else None,
        extraction_status=job_statuses.get(extraction_run.status_id) if extraction_run else None,
        review_status=review_statuses.get(review_task.status_id) if review_task else None,
        last_error=last_error,
    )
