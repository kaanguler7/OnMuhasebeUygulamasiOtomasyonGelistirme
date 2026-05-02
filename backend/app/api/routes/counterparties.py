from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_company_user
from app.models.all_models import (
    ARAPMovement,
    AccountingEntry,
    AccountingEntryLine,
    ChartAccount,
    CompanyUser,
    Counterparty,
    CounterpartyAccount,
    CounterpartyType,
    Currency,
    Document,
    DocumentStatus,
    DocumentType,
    MovementDirection,
    PaymentStatus,
)
from app.schemas.counterparty import (
    CounterpartyAccountOut,
    CounterpartyCreate,
    CounterpartyDetailOut,
    CounterpartyMovementOut,
    CounterpartyOut,
    CounterpartyRecentDocumentOut,
)
from app.services.audit import record_audit_log
from app.services.counterparty_accounts import ensure_counterparty_accounts, list_counterparty_accounts
from app.services.reference_data import build_code_map


router = APIRouter()


def _display_currency(code: str | None) -> str:
    _ = code
    return "TL"


def _serialize_counterparty_accounts(accounts: list[ChartAccount]) -> list[CounterpartyAccountOut]:
    return [
        CounterpartyAccountOut(
            code=account.code,
            name=account.name,
            parent_code=account.code.split(".")[0],
        )
        for account in accounts
    ]


def _empty_counterparty_summary() -> dict:
    return {
        "open_balance": Decimal("0.00"),
        "open_balance_direction": None,
        "document_count": 0,
        "unpaid_document_count": 0,
        "last_document_date": None,
    }


def _counterparty_type_maps(db: Session) -> tuple[dict[int, str], dict[int, str]]:
    rows = db.execute(select(CounterpartyType.id, CounterpartyType.code, CounterpartyType.name)).all()
    return (
        {counterparty_type_id: code for counterparty_type_id, code, _ in rows},
        {counterparty_type_id: name for counterparty_type_id, _, name in rows},
    )


def _accounts_by_counterparty(db: Session, counterparty_ids: list[int]) -> dict[int, list[ChartAccount]]:
    accounts_by_counterparty: dict[int, list[ChartAccount]] = {
        counterparty_id: [] for counterparty_id in counterparty_ids
    }
    if not counterparty_ids:
        return accounts_by_counterparty

    rows = db.execute(
        select(CounterpartyAccount.counterparty_id, ChartAccount)
        .join(ChartAccount, ChartAccount.id == CounterpartyAccount.account_id)
        .where(CounterpartyAccount.counterparty_id.in_(counterparty_ids))
        .order_by(ChartAccount.code.asc())
    ).all()
    for counterparty_id, account in rows:
        accounts_by_counterparty.setdefault(counterparty_id, []).append(account)
    return accounts_by_counterparty


def _account_codes_by_document(db: Session, document_ids: list[int]) -> dict[int, list[str]]:
    account_codes_by_document: dict[int, list[str]] = {document_id: [] for document_id in document_ids}
    if not document_ids:
        return account_codes_by_document

    rows = db.execute(
        select(AccountingEntry.document_id, ChartAccount.code)
        .join(AccountingEntryLine, AccountingEntryLine.entry_id == AccountingEntry.id)
        .join(ChartAccount, ChartAccount.id == AccountingEntryLine.account_id)
        .where(AccountingEntry.document_id.in_(document_ids))
        .order_by(ChartAccount.code.asc())
    ).all()
    for document_id, code in rows:
        if code not in account_codes_by_document.setdefault(document_id, []):
            account_codes_by_document[document_id].append(code)
    return account_codes_by_document


def _counterparty_summaries(db: Session, counterparty_ids: list[int]) -> dict[int, dict]:
    summaries = {counterparty_id: _empty_counterparty_summary() for counterparty_id in counterparty_ids}
    if not counterparty_ids:
        return summaries

    document_rows = db.execute(
        select(
            Document.counterparty_id,
            func.count(Document.id),
            func.max(Document.issue_date),
        )
        .where(Document.counterparty_id.in_(counterparty_ids))
        .group_by(Document.counterparty_id)
    ).all()
    for counterparty_id, document_count, last_document_date in document_rows:
        if counterparty_id in summaries:
            summaries[counterparty_id]["document_count"] = int(document_count or 0)
            summaries[counterparty_id]["last_document_date"] = last_document_date

    unpaid_status = db.scalar(select(PaymentStatus).where(PaymentStatus.code == "unpaid"))
    if not unpaid_status:
        return summaries

    direction_codes = build_code_map(db, MovementDirection)
    direction_sets: dict[int, set[str]] = {}
    movement_rows = db.execute(
        select(
            ARAPMovement.counterparty_id,
            ARAPMovement.direction_id,
            func.count(ARAPMovement.id),
            func.coalesce(func.sum(ARAPMovement.amount), 0),
        )
        .where(
            ARAPMovement.counterparty_id.in_(counterparty_ids),
            ARAPMovement.payment_status_id == unpaid_status.id,
        )
        .group_by(ARAPMovement.counterparty_id, ARAPMovement.direction_id)
    ).all()
    for counterparty_id, direction_id, movement_count, total_amount in movement_rows:
        if counterparty_id not in summaries:
            continue
        summaries[counterparty_id]["open_balance"] += Decimal(total_amount or 0)
        summaries[counterparty_id]["unpaid_document_count"] += int(movement_count or 0)
        direction_sets.setdefault(counterparty_id, set()).add(direction_codes.get(direction_id, "unknown"))

    for counterparty_id, directions in direction_sets.items():
        summaries[counterparty_id]["open_balance_direction"] = (
            next(iter(directions)) if len(directions) == 1 else "mixed"
        )
    return summaries


def _serialize_counterparty_row(
    row: Counterparty,
    accounts: list[ChartAccount],
    summary: dict,
    type_codes: dict[int, str],
    type_names: dict[int, str],
) -> CounterpartyOut:
    counterparty_type = type_codes.get(row.counterparty_type_id, "vendor")
    return CounterpartyOut(
        id=row.id,
        legal_name=row.legal_name,
        tax_id=row.tax_id,
        tax_office=row.tax_office,
        email=row.email,
        phone=row.phone,
        counterparty_type=counterparty_type,
        counterparty_type_label=type_names.get(row.counterparty_type_id, counterparty_type),
        accounts=_serialize_counterparty_accounts(accounts),
        **summary,
    )


def _serialize_counterparty(row: Counterparty, db: Session) -> CounterpartyOut:
    type_codes, type_names = _counterparty_type_maps(db)
    return _serialize_counterparty_row(
        row,
        list_counterparty_accounts(db, row.id),
        _counterparty_summaries(db, [row.id])[row.id],
        type_codes,
        type_names,
    )


def _serialize_counterparty_movements(db: Session, counterparty_id: int) -> list[CounterpartyMovementOut]:
    direction_codes = build_code_map(db, MovementDirection)
    payment_status_codes = build_code_map(db, PaymentStatus)
    rows = db.execute(
        select(ARAPMovement, Document.document_number, Document.issue_date, Currency.code)
        .outerjoin(Document, Document.id == ARAPMovement.source_document_id)
        .outerjoin(Currency, Currency.id == ARAPMovement.currency_id)
        .where(ARAPMovement.counterparty_id == counterparty_id)
        .order_by(ARAPMovement.id.desc())
    ).all()
    return [
        CounterpartyMovementOut(
            id=item.id,
            direction=direction_codes.get(item.direction_id, "debit"),
            amount=item.amount,
            currency=_display_currency(currency_code),
            due_date=item.due_date,
            payment_status=payment_status_codes.get(item.payment_status_id, "unknown"),
            source_document_id=item.source_document_id,
            document_number=document_number,
            document_date=document_date,
        )
        for item, document_number, document_date, currency_code in rows
    ]


@router.get("", response_model=list[CounterpartyOut])
def list_counterparties(
    search: str | None = Query(default=None),
    counterparty_type: str | None = Query(default=None),
    account_code: str | None = Query(default=None),
    limit: int | None = Query(default=None, ge=1, le=50),
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> list[CounterpartyOut]:
    stmt = select(Counterparty).where(Counterparty.company_id == company_user.company_id)

    normalized_type = (counterparty_type or "").strip()
    if normalized_type:
        type_row = db.scalar(select(CounterpartyType).where(CounterpartyType.code == normalized_type))
        if not type_row:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Geçersiz cari tipi")
        stmt = stmt.where(Counterparty.counterparty_type_id == type_row.id)

    normalized_account_code = (account_code or "").strip()
    if normalized_account_code:
        account_counterparties = (
            select(CounterpartyAccount.counterparty_id)
            .join(ChartAccount, ChartAccount.id == CounterpartyAccount.account_id)
            .where(ChartAccount.code.like(f"{normalized_account_code}%"))
        )
        stmt = stmt.where(Counterparty.id.in_(account_counterparties))

    normalized_search = (search or "").strip().lower()
    if normalized_search:
        pattern = f"%{normalized_search}%"
        account_matches = (
            select(CounterpartyAccount.counterparty_id)
            .join(ChartAccount, ChartAccount.id == CounterpartyAccount.account_id)
            .where(
                or_(
                    func.lower(ChartAccount.code).like(pattern),
                    func.lower(ChartAccount.name).like(pattern),
                )
            )
        )
        stmt = stmt.where(
            or_(
                func.lower(Counterparty.legal_name).like(pattern),
                func.lower(func.coalesce(Counterparty.tax_id, "")).like(pattern),
                func.lower(func.coalesce(Counterparty.tax_office, "")).like(pattern),
                func.lower(func.coalesce(Counterparty.email, "")).like(pattern),
                func.lower(func.coalesce(Counterparty.phone, "")).like(pattern),
                Counterparty.id.in_(account_matches),
            )
        )

    stmt = stmt.order_by(Counterparty.legal_name.asc())
    if limit is not None:
        stmt = stmt.limit(limit)

    rows = db.scalars(stmt).all()
    counterparty_ids = [row.id for row in rows]
    accounts_by_id = _accounts_by_counterparty(db, counterparty_ids)
    summaries_by_id = _counterparty_summaries(db, counterparty_ids)
    type_codes, type_names = _counterparty_type_maps(db)
    return [
        _serialize_counterparty_row(
            row,
            accounts_by_id.get(row.id, []),
            summaries_by_id.get(row.id, _empty_counterparty_summary()),
            type_codes,
            type_names,
        )
        for row in rows
    ]


@router.post("", response_model=CounterpartyOut, status_code=status.HTTP_201_CREATED)
def create_counterparty(
    payload: CounterpartyCreate,
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> CounterpartyOut:
    counterparty_type = db.scalar(
        select(CounterpartyType).where(CounterpartyType.code == payload.counterparty_type_code)
    )
    if not counterparty_type:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Geçersiz cari tipi")
    if payload.tax_id:
        existing = db.scalar(
            select(Counterparty).where(
                Counterparty.company_id == company_user.company_id,
                Counterparty.tax_id == payload.tax_id,
            )
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Aynı vergi numarasına sahip cari zaten mevcut",
            )
    row = Counterparty(
        company_id=company_user.company_id,
        counterparty_type_id=counterparty_type.id,
        legal_name=payload.legal_name,
        tax_id=payload.tax_id,
        tax_office=payload.tax_office,
        email=payload.email,
        phone=payload.phone,
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cari kaydı benzersizlik kuralını ihlal ediyor",
        ) from exc
    record_audit_log(
        db,
        user_id=company_user.user_id,
        company_id=company_user.company_id,
        entity_name="counterparty",
        entity_id=row.id,
        action_code="create_counterparty",
        after=payload.model_dump(mode="json"),
    )
    ensure_counterparty_accounts(db, row, payload.counterparty_type_code)
    db.commit()
    db.refresh(row)
    return _serialize_counterparty(row, db)


@router.get("/{counterparty_id}", response_model=CounterpartyDetailOut)
def get_counterparty(
    counterparty_id: int,
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> CounterpartyDetailOut:
    counterparty = db.get(Counterparty, counterparty_id)
    if not counterparty or counterparty.company_id != company_user.company_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cari bulunamadı")

    document_types = build_code_map(db, DocumentType)
    document_statuses = build_code_map(db, DocumentStatus)
    currencies = build_code_map(db, Currency)
    documents = db.scalars(
        select(Document).where(Document.counterparty_id == counterparty.id).order_by(Document.id.desc()).limit(10)
    ).all()
    account_codes_by_document = _account_codes_by_document(db, [doc.id for doc in documents])

    return CounterpartyDetailOut(
        **_serialize_counterparty(counterparty, db).model_dump(),
        recent_documents=[
            CounterpartyRecentDocumentOut(
                id=doc.id,
                document_number=doc.document_number,
                issue_date=doc.issue_date,
                document_type=document_types.get(doc.document_type_id, "receipt"),
                document_status=document_statuses.get(doc.document_status_id, "uploaded"),
                grand_total=doc.grand_total,
                currency=_display_currency(currencies.get(doc.currency_id, "TRY")),
                account_codes=account_codes_by_document.get(doc.id, []),
            )
            for doc in documents
        ],
        movements=_serialize_counterparty_movements(db, counterparty.id),
    )


@router.get("/{counterparty_id}/movements", response_model=list[CounterpartyMovementOut])
def list_movements(
    counterparty_id: int,
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> list[CounterpartyMovementOut]:
    counterparty = db.get(Counterparty, counterparty_id)
    if not counterparty or counterparty.company_id != company_user.company_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cari bulunamadı")

    return _serialize_counterparty_movements(db, counterparty_id)
