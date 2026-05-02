from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_company_user
from app.models.all_models import (
    ARAPMovement,
    CompanyUser,
    Counterparty,
    CounterpartyType,
    Currency,
    Document,
    DocumentStatus,
    DocumentType,
    ExtractionRun,
    MovementDirection,
)
from app.schemas.document import DocumentExtractionSchema
from app.schemas.dashboard import (
    DashboardDailyTotal,
    DashboardLatestDocument,
    DashboardStatusBreakdownItem,
    DashboardSummary,
    DashboardTopCounterparty,
)
from app.services.document_flow import infer_business_flow
from app.services.reference_data import build_code_map


router = APIRouter()


def _infer_document_direction(
    *,
    extraction: DocumentExtractionSchema | None,
    document_type: str,
    counterparty_type: str | None,
    movement_direction: str | None,
) -> str:
    return infer_business_flow(
        extraction=extraction,
        movement_direction=movement_direction,
        counterparty_type=counterparty_type,
        document_type=document_type,
    )


@router.get("/summary", response_model=DashboardSummary)
def get_dashboard(
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> DashboardSummary:
    company_id = company_user.company_id
    today = datetime.now(UTC).date()
    period_start = today - timedelta(days=30)
    period_label = "Son 30 gün"
    statuses = build_code_map(db, DocumentStatus)
    status_names = {item.code: item.name for item in db.scalars(select(DocumentStatus)).all()}
    document_types = build_code_map(db, DocumentType)
    counterparty_types = build_code_map(db, CounterpartyType)
    currencies = build_code_map(db, Currency)
    movement_directions = build_code_map(db, MovementDirection)
    rows = db.execute(
        select(Document, Counterparty.legal_name, Counterparty.counterparty_type_id, ARAPMovement.direction_id)
        .outerjoin(Counterparty, Counterparty.id == Document.counterparty_id)
        .outerjoin(ARAPMovement, ARAPMovement.source_document_id == Document.id)
        .where(Document.company_id == company_id)
        .order_by(Document.created_at.desc())
    ).all()
    extraction_rows = db.scalars(
        select(ExtractionRun)
        .join(Document, Document.id == ExtractionRun.document_id)
        .where(Document.company_id == company_id)
        .order_by(ExtractionRun.document_id.asc(), ExtractionRun.id.desc())
    ).all()
    extraction_map: dict[int, DocumentExtractionSchema] = {}
    for run in extraction_rows:
        if run.document_id in extraction_map or not run.normalized_output_json:
            continue
        try:
            extraction_map[run.document_id] = DocumentExtractionSchema.model_validate_json(
                run.normalized_output_json
            )
        except Exception:
            continue

    pending_review_count = 0
    failed_count = 0
    uploaded_today_count = 0
    approved_count = 0
    total_documents = 0
    total_income = Decimal("0.00")
    total_expense = Decimal("0.00")
    total_vat = Decimal("0.00")
    confidence_total = Decimal("0.00")
    confidence_count = 0
    status_counts: dict[str, int] = {}
    top_counterparty_totals: dict[int, dict[str, Decimal | int | str]] = {}
    latest_documents: list[DashboardLatestDocument] = []
    daily_totals_index: dict[date, DashboardDailyTotal] = {}

    for offset in range(6, -1, -1):
        current_day = today - timedelta(days=offset)
        daily_totals_index[current_day] = DashboardDailyTotal(
            date=current_day,
            label=current_day.strftime("%d %b"),
        )

    for document, counterparty_name, counterparty_type_id, movement_direction_id in rows:
        total_documents += 1
        status_code = statuses.get(document.document_status_id, "uploaded")
        status_counts[status_code] = status_counts.get(status_code, 0) + 1
        document_type = document_types.get(document.document_type_id, "receipt")
        counterparty_type = counterparty_types.get(counterparty_type_id) if counterparty_type_id else None
        movement_direction = (
            movement_directions.get(movement_direction_id) if movement_direction_id else None
        )
        extraction = extraction_map.get(document.id)
        amount = document.grand_total or Decimal("0.00")
        vat_amount = document.vat_total or Decimal("0.00")
        effective_date = document.created_at.date()
        direction = _infer_document_direction(
            extraction=extraction,
            document_type=document_type,
            counterparty_type=counterparty_type,
            movement_direction=movement_direction,
        )

        if status_code == "needs_review":
            pending_review_count += 1
        if status_code == "failed":
            failed_count += 1
        if status_code == "approved":
            approved_count += 1
        if document.created_at.date() == today:
            uploaded_today_count += 1
        if document.confidence_score is not None:
            confidence_total += document.confidence_score
            confidence_count += 1

        if period_start <= effective_date <= today:
            total_vat += vat_amount
            if direction == "income":
                total_income += amount
            else:
                total_expense += amount

        if effective_date in daily_totals_index:
            bucket = daily_totals_index[effective_date]
            bucket.document_count += 1
            if direction == "income":
                bucket.income_total += amount
            else:
                bucket.expense_total += amount

        if counterparty_name and amount > 0 and period_start <= effective_date <= today:
            current_counterparty = top_counterparty_totals.setdefault(
                document.counterparty_id or 0,
                {"id": document.counterparty_id or 0, "legal_name": counterparty_name, "total_amount": Decimal("0.00"), "document_count": 0},
            )
            current_counterparty["total_amount"] += amount
            current_counterparty["document_count"] += 1

        if len(latest_documents) < 6:
            latest_documents.append(
                DashboardLatestDocument(
                    id=document.id,
                    document_number=document.document_number,
                    grand_total=document.grand_total,
                    document_status=status_code,
                    document_type=document_type,
                    issue_date=document.issue_date,
                    counterparty_name=counterparty_name,
                    currency=currencies.get(document.currency_id, "TRY"),
                    created_at=document.created_at,
                )
            )

    ordered_statuses = ["approved", "needs_review", "processing", "uploaded", "failed", "rejected"]
    status_breakdown = [
        DashboardStatusBreakdownItem(
            code=status_code,
            label=status_names.get(status_code, status_code),
            count=status_counts.get(status_code, 0),
        )
        for status_code in ordered_statuses
        if status_counts.get(status_code, 0) > 0
    ]

    remaining_statuses = [
        DashboardStatusBreakdownItem(
            code=status_code,
            label=status_names.get(status_code, status_code),
            count=count,
        )
        for status_code, count in status_counts.items()
        if status_code not in ordered_statuses
    ]
    status_breakdown.extend(sorted(remaining_statuses, key=lambda item: item.count, reverse=True))

    top_counterparties = [
        DashboardTopCounterparty(
            id=int(item["id"]),
            legal_name=str(item["legal_name"]),
            total_amount=Decimal(item["total_amount"]),
            document_count=int(item["document_count"]),
        )
        for item in sorted(
            top_counterparty_totals.values(),
            key=lambda value: (Decimal(value["total_amount"]), int(value["document_count"])),
            reverse=True,
        )[:5]
        if int(item["id"]) > 0
    ]

    average_confidence = (
        (confidence_total / confidence_count).quantize(Decimal("0.01"))
        if confidence_count
        else Decimal("0.00")
    )

    return DashboardSummary(
        period_label=period_label,
        pending_review_count=pending_review_count,
        failed_count=failed_count,
        uploaded_today_count=uploaded_today_count,
        approved_count=approved_count,
        total_documents=total_documents,
        total_income=total_income,
        total_expense=total_expense,
        total_vat=total_vat,
        net_cashflow=total_income - total_expense,
        average_confidence_score=average_confidence,
        latest_documents=latest_documents,
        status_breakdown=status_breakdown,
        daily_totals=list(daily_totals_index.values()),
        top_counterparties=top_counterparties,
    )
