from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_company_user
from app.models.all_models import CompanyUser, Document, DocumentStatus
from app.schemas.dashboard import DashboardSummary


router = APIRouter()


@router.get("/summary", response_model=DashboardSummary)
def get_dashboard(
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> DashboardSummary:
    company_id = company_user.company_id
    today = datetime.now(UTC).date()
    pending_status = db.scalar(select(DocumentStatus).where(DocumentStatus.code == "needs_review"))
    failed_status = db.scalar(select(DocumentStatus).where(DocumentStatus.code == "failed"))

    pending_review_count = (
        db.scalar(
            select(func.count(Document.id)).where(
                Document.company_id == company_id,
                Document.document_status_id == pending_status.id if pending_status else -1,
            )
        )
        or 0
    )
    failed_count = (
        db.scalar(
            select(func.count(Document.id)).where(
                Document.company_id == company_id,
                Document.document_status_id == failed_status.id if failed_status else -1,
            )
        )
        or 0
    )
    uploaded_today_count = (
        db.scalar(
            select(func.count(Document.id)).where(
                Document.company_id == company_id,
                func.date(Document.created_at) == today.isoformat(),
            )
        )
        or 0
    )

    latest_documents = []
    rows = db.scalars(
        select(Document).where(Document.company_id == company_id).order_by(Document.created_at.desc()).limit(5)
    ).all()
    for item in rows:
        latest_documents.append(
            {
                "id": item.id,
                "document_number": item.document_number,
                "grand_total": float(item.grand_total) if item.grand_total is not None else None,
            }
        )

    return DashboardSummary(
        pending_review_count=pending_review_count,
        failed_count=failed_count,
        uploaded_today_count=uploaded_today_count,
        latest_documents=latest_documents,
    )

