from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.all_models import ChartAccount, Counterparty, CounterpartyAccount, CounterpartyType


def _parent_account_for_counterparty_type(counterparty_type_code: str | None) -> list[str]:
    if counterparty_type_code == "customer":
        return ["120"]
    if counterparty_type_code == "mixed":
        return ["120", "320"]
    return ["320"]


def _muavin_code(parent_code: str, counterparty_id: int) -> str:
    return f"{parent_code}.01.{counterparty_id:06d}"


def get_or_create_counterparty_account(
    db: Session,
    counterparty: Counterparty,
    parent_code: str,
) -> ChartAccount:
    parent = db.scalar(select(ChartAccount).where(ChartAccount.code == parent_code))
    if not parent:
        raise ValueError(f"{parent_code} ana hesap kodu bulunamadı.")

    existing_link = db.scalar(
        select(CounterpartyAccount).where(
            CounterpartyAccount.counterparty_id == counterparty.id,
            CounterpartyAccount.parent_account_id == parent.id,
        )
    )
    if existing_link:
        account = db.get(ChartAccount, existing_link.account_id)
        if account:
            return account

    code = _muavin_code(parent_code, counterparty.id)
    account = db.scalar(select(ChartAccount).where(ChartAccount.code == code))
    if not account:
        account = ChartAccount(
            code=code,
            name=counterparty.legal_name,
            account_class=parent.account_class,
            account_group=f"{parent.code} {parent.name} Muavinleri",
            normal_balance=parent.normal_balance,
            is_postable=True,
            is_active=True,
        )
        db.add(account)
        db.flush()

    db.add(
        CounterpartyAccount(
            company_id=counterparty.company_id,
            counterparty_id=counterparty.id,
            parent_account_id=parent.id,
            account_id=account.id,
        )
    )
    db.flush()
    return account


def ensure_counterparty_accounts(
    db: Session,
    counterparty: Counterparty,
    counterparty_type_code: str | None,
) -> list[ChartAccount]:
    return [
        get_or_create_counterparty_account(db, counterparty, parent_code)
        for parent_code in _parent_account_for_counterparty_type(counterparty_type_code)
    ]


def list_counterparty_accounts(db: Session, counterparty_id: int) -> list[ChartAccount]:
    rows = db.scalars(
        select(ChartAccount)
        .join(CounterpartyAccount, CounterpartyAccount.account_id == ChartAccount.id)
        .where(CounterpartyAccount.counterparty_id == counterparty_id)
        .order_by(ChartAccount.code.asc())
    ).all()
    return list(rows)


def backfill_counterparty_accounts(db: Session) -> int:
    rows = db.execute(
        select(Counterparty, CounterpartyType.code)
        .join(CounterpartyType, CounterpartyType.id == Counterparty.counterparty_type_id)
        .order_by(Counterparty.id.asc())
    ).all()
    created_or_existing = 0
    for counterparty, counterparty_type_code in rows:
        created_or_existing += len(
            ensure_counterparty_accounts(db, counterparty, counterparty_type_code)
        )
    return created_or_existing
