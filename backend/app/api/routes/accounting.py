from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_company_user
from app.models.all_models import AccountingEntry, AccountingEntryLine, ChartAccount, CompanyUser, Counterparty, Document
from app.schemas.accounting import AccountPlanDocument, AccountPlanSummary, AccountPlanSummaryItem, ChartAccountOut


router = APIRouter()
DATE_BASIS_LABELS = {
    "uploaded": "Yükleme tarihi",
    "document": "Belge/fiş tarihi",
}


def _account_meaning(account: ChartAccount) -> str:
    normal_balance = "Borç çalışır" if account.normal_balance == "debit" else "Alacak çalışır"
    if account.code.startswith("120"):
        return f"Müşterilerden alacakların izlendiği cari/muavin hesap. {normal_balance}."
    if account.code.startswith("191"):
        return f"Alış ve gider belgelerindeki indirilecek KDV tutarları bu hesapta izlenir. {normal_balance}."
    if account.code.startswith("320"):
        return f"Tedarikçilere olan borçların izlendiği cari/muavin hesap. {normal_balance}."
    if account.code.startswith("391"):
        return f"Satış belgelerinde hesaplanan KDV yükümlülüğü bu hesapta izlenir. {normal_balance}."
    if account.code.startswith("600"):
        return f"Satışlardan oluşan ana gelir hesabıdır. {normal_balance}."
    if account.code.startswith("770"):
        return f"Genel yönetim ve operasyon giderlerinin izlendiği gider hesabıdır. {normal_balance}."
    return f"{account.account_group} içinde kullanılan hesap. {normal_balance}."


def _income_amount(account_code: str, debit: Decimal, credit: Decimal) -> Decimal:
    if account_code.startswith("6"):
        return max(credit - debit, Decimal("0.00"))
    return Decimal("0.00")


def _expense_amount(account_code: str, debit: Decimal, credit: Decimal) -> Decimal:
    if account_code.startswith("7"):
        return max(debit - credit, Decimal("0.00"))
    return Decimal("0.00")


def _net_balance(normal_balance: str, debit: Decimal, credit: Decimal) -> Decimal:
    if normal_balance == "credit":
        return credit - debit
    return debit - credit


@router.get("/accounts", response_model=list[ChartAccountOut])
def list_chart_accounts(
    search: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    _: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> list[ChartAccountOut]:
    stmt = select(ChartAccount).where(ChartAccount.is_active.is_(True))
    normalized_search = (search or "").strip().lower()
    if normalized_search:
        pattern = f"%{normalized_search}%"
        stmt = stmt.where(
            or_(
                func.lower(ChartAccount.code).like(pattern),
                func.lower(ChartAccount.name).like(pattern),
            )
        )
    rows = db.scalars(stmt.order_by(ChartAccount.code.asc()).limit(limit)).all()
    return [ChartAccountOut.model_validate(row, from_attributes=True) for row in rows]


@router.get("/account-plan-summary", response_model=AccountPlanSummary)
def get_account_plan_summary(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    date_basis: str = Query(default="uploaded", pattern="^(uploaded|document)$"),
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> AccountPlanSummary:
    today = datetime.now(UTC).date()
    resolved_end_date = end_date or today
    resolved_start_date = start_date or (resolved_end_date - timedelta(days=30))
    if resolved_start_date > resolved_end_date:
        resolved_start_date, resolved_end_date = resolved_end_date, resolved_start_date
    if date_basis == "document":
        date_filters = (
            func.coalesce(AccountingEntry.entry_date, Document.issue_date) >= resolved_start_date,
            func.coalesce(AccountingEntry.entry_date, Document.issue_date) <= resolved_end_date,
        )
    else:
        start_datetime = datetime.combine(resolved_start_date, time.min)
        end_datetime = datetime.combine(resolved_end_date + timedelta(days=1), time.min)
        effective_created_at = func.coalesce(Document.created_at, AccountingEntry.created_at)
        date_filters = (
            effective_created_at >= start_datetime,
            effective_created_at < end_datetime,
        )

    accounts = db.scalars(
        select(ChartAccount).where(ChartAccount.is_active.is_(True)).order_by(ChartAccount.code.asc())
    ).all()
    totals_by_account: dict[int, dict[str, Decimal | int]] = {
        account.id: {
            "total_debit": Decimal("0.00"),
            "total_credit": Decimal("0.00"),
            "document_count": 0,
        }
        for account in accounts
    }
    documents_by_account: dict[int, list[AccountPlanDocument]] = {account.id: [] for account in accounts}

    rows = db.execute(
        select(
            AccountingEntryLine.account_id,
            func.coalesce(func.sum(AccountingEntryLine.debit), 0),
            func.coalesce(func.sum(AccountingEntryLine.credit), 0),
            func.count(func.distinct(AccountingEntry.document_id)),
        )
        .join(AccountingEntry, AccountingEntry.id == AccountingEntryLine.entry_id)
        .outerjoin(Document, Document.id == AccountingEntry.document_id)
        .where(
            AccountingEntry.company_id == company_user.company_id,
            *date_filters,
        )
        .group_by(AccountingEntryLine.account_id)
    ).all()
    for account_id, debit_total, credit_total, document_count in rows:
        if account_id not in totals_by_account:
            continue
        totals_by_account[account_id] = {
            "total_debit": Decimal(debit_total or 0),
            "total_credit": Decimal(credit_total or 0),
            "document_count": int(document_count or 0),
        }

    document_rows = db.execute(
        select(
            AccountingEntryLine.account_id,
            Document.id,
            Document.document_number,
            Document.issue_date,
            Document.created_at,
            Counterparty.legal_name,
            Document.grand_total,
            func.coalesce(func.sum(AccountingEntryLine.debit), 0),
            func.coalesce(func.sum(AccountingEntryLine.credit), 0),
        )
        .join(AccountingEntry, AccountingEntry.id == AccountingEntryLine.entry_id)
        .outerjoin(Document, Document.id == AccountingEntry.document_id)
        .outerjoin(Counterparty, Counterparty.id == Document.counterparty_id)
        .where(
            AccountingEntry.company_id == company_user.company_id,
            Document.id.is_not(None),
            *date_filters,
        )
        .group_by(
            AccountingEntryLine.account_id,
            Document.id,
            Document.document_number,
            Document.issue_date,
            Document.created_at,
            Counterparty.legal_name,
            Document.grand_total,
        )
        .order_by(Document.created_at.desc(), Document.id.desc())
    ).all()
    for account_id, document_id, document_number, issue_date, created_at, counterparty_name, grand_total, debit, credit in document_rows:
        if account_id not in documents_by_account:
            continue
        documents_by_account[account_id].append(
            AccountPlanDocument(
                id=document_id,
                document_number=document_number,
                issue_date=issue_date,
                created_at=created_at,
                counterparty_name=counterparty_name,
                grand_total=grand_total,
                line_debit=Decimal(debit or 0),
                line_credit=Decimal(credit or 0),
            )
        )

    items: list[AccountPlanSummaryItem] = []
    total_income = Decimal("0.00")
    total_expense = Decimal("0.00")
    total_debit = Decimal("0.00")
    total_credit = Decimal("0.00")
    active_account_count = 0

    for account in accounts:
        totals = totals_by_account[account.id]
        debit = Decimal(totals["total_debit"])
        credit = Decimal(totals["total_credit"])
        income = _income_amount(account.code, debit, credit)
        expense = _expense_amount(account.code, debit, credit)
        document_count = int(totals["document_count"])
        if debit or credit or document_count:
            active_account_count += 1
        total_income += income
        total_expense += expense
        total_debit += debit
        total_credit += credit
        items.append(
            AccountPlanSummaryItem(
                code=account.code,
                name=account.name,
                meaning=_account_meaning(account),
                account_class=account.account_class,
                account_group=account.account_group,
                normal_balance=account.normal_balance,
                total_debit=debit,
                total_credit=credit,
                income_total=income,
                expense_total=expense,
                net_balance=_net_balance(account.normal_balance, debit, credit),
                document_count=document_count,
                documents=documents_by_account.get(account.id, []),
            )
        )

    return AccountPlanSummary(
        start_date=resolved_start_date,
        end_date=resolved_end_date,
        date_basis=date_basis,
        date_basis_label=DATE_BASIS_LABELS[date_basis],
        period_label=f"{resolved_start_date:%d.%m.%Y} - {resolved_end_date:%d.%m.%Y}",
        total_income=total_income,
        total_expense=total_expense,
        net_result=total_income - total_expense,
        total_debit=total_debit,
        total_credit=total_credit,
        account_count=len(items),
        active_account_count=active_account_count,
        items=items,
    )
