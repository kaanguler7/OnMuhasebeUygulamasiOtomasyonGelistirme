from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.all_models import (
    AccountingEntry,
    AccountingEntryLine,
    ChartAccount,
    Counterparty,
    CounterpartyType,
    Document,
    DocumentLineItem,
    DocumentStatus,
    DocumentType,
)
from app.services.document_flow import infer_business_flow
from app.services.counterparty_accounts import get_or_create_counterparty_account
from app.services.reference_data import build_code_map


MONEY = Decimal("0.01")


def _money(value: Decimal | int | str | None) -> Decimal:
    return Decimal(value or "0").quantize(MONEY, rounding=ROUND_HALF_UP)


def _account(db: Session, code: str) -> ChartAccount:
    account = db.scalar(select(ChartAccount).where(ChartAccount.code == code))
    if not account:
        raise ValueError(f"{code} hesap kodu bulunamadı.")
    return account


def _classify_expense_account(description: str) -> str:
    normalized = description.lower()
    if any(keyword in normalized for keyword in ("ticari mal", "stok", "ürün", "urun", "emtia")):
        return "153"
    if any(keyword in normalized for keyword in ("hammadde", "malzeme", "ilk madde")):
        return "150"
    if any(keyword in normalized for keyword in ("bilgisayar", "demirbaş", "demirbas", "ekipman", "makine")):
        return "255"
    if any(keyword in normalized for keyword in ("reklam", "kargo", "pazarlama", "satış", "satis")):
        return "760"
    if any(keyword in normalized for keyword in ("faiz", "komisyon", "banka masraf", "kur fark")):
        return "780"
    return "770"


def _business_flow_for_document(db: Session, document: Document) -> str:
    counterparty_type = None
    if document.counterparty_id:
        counterparty = db.get(Counterparty, document.counterparty_id)
        if counterparty:
            counterparty_type = build_code_map(db, CounterpartyType).get(counterparty.counterparty_type_id)
    return infer_business_flow(
        counterparty_type=counterparty_type,
        document_type=build_code_map(db, DocumentType).get(document.document_type_id, "receipt"),
    )


def _counterparty_account_for_flow(
    db: Session,
    document: Document,
    flow: str,
) -> ChartAccount:
    parent_code = "120" if flow == "income" else "320"
    if document.counterparty_id:
        counterparty = db.get(Counterparty, document.counterparty_id)
        if counterparty:
            return get_or_create_counterparty_account(db, counterparty, parent_code)
    return _account(db, parent_code)


def _document_base_amount(document: Document, line_items: list[DocumentLineItem]) -> Decimal:
    if document.subtotal is not None:
        return _money(document.subtotal)
    if document.grand_total is not None and document.vat_total is not None:
        return _money(document.grand_total - document.vat_total)
    total = sum((_money(item.line_total) for item in line_items), Decimal("0.00"))
    if total:
        return _money(total)
    return _money(document.grand_total)


def _line_amounts(
    document: Document,
    line_items: list[DocumentLineItem],
) -> list[tuple[DocumentLineItem | None, Decimal]]:
    base_amount = _document_base_amount(document, line_items)
    if not line_items:
        return [(None, base_amount)] if base_amount else []

    raw_total = sum((_money(item.line_total) for item in line_items), Decimal("0.00"))
    if not raw_total:
        return [(line_items[0], base_amount)] if base_amount else []

    rows: list[tuple[DocumentLineItem | None, Decimal]] = []
    allocated = Decimal("0.00")
    for index, item in enumerate(line_items, start=1):
        if index == len(line_items):
            amount = _money(base_amount - allocated)
        else:
            amount = _money(base_amount * (_money(item.line_total) / raw_total))
            allocated += amount
        if amount:
            rows.append((item, amount))
    return rows


def _append_line(
    entry: AccountingEntry,
    *,
    line_no: int,
    account: ChartAccount,
    description: str,
    debit: Decimal = Decimal("0.00"),
    credit: Decimal = Decimal("0.00"),
    counterparty_id: int | None = None,
    document_line_item_id: int | None = None,
) -> None:
    entry.lines.append(
        AccountingEntryLine(
            line_no=line_no,
            account_id=account.id,
            counterparty_id=counterparty_id,
            document_line_item_id=document_line_item_id,
            description=description[:500],
            debit=_money(debit),
            credit=_money(credit),
        )
    )


def build_document_accounting_entry(
    db: Session,
    document: Document,
    *,
    business_flow: str | None = None,
) -> AccountingEntry | None:
    document_type = build_code_map(db, DocumentType).get(document.document_type_id, "receipt")
    if document_type == "delivery_note":
        return None

    grand_total = _money(document.grand_total)
    if not grand_total:
        return None

    flow = business_flow or _business_flow_for_document(db, document)
    line_items = db.scalars(
        select(DocumentLineItem)
        .where(DocumentLineItem.document_id == document.id)
        .order_by(DocumentLineItem.line_no.asc())
    ).all()
    vat_total = _money(document.vat_total)

    entry = db.scalar(select(AccountingEntry).where(AccountingEntry.document_id == document.id))
    if not entry:
        entry = AccountingEntry(
            company_id=document.company_id,
            document_id=document.id,
            status="draft",
        )
        db.add(entry)
        db.flush()
    else:
        entry.lines.clear()

    entry.entry_date = document.issue_date
    entry.description = f"Belge #{document.id} muhasebe fişi taslağı"
    line_no = 1

    if flow == "income":
        _append_line(
            entry,
            line_no=line_no,
            account=_counterparty_account_for_flow(db, document, flow),
            description=document.document_number or "Satış belgesi cari alacak",
            debit=grand_total,
            counterparty_id=document.counterparty_id,
        )
        line_no += 1
        for item, amount in _line_amounts(document, line_items):
            _append_line(
                entry,
                line_no=line_no,
                account=_account(db, "600"),
                description=item.description if item else "Satış geliri",
                credit=amount,
                document_line_item_id=item.id if item else None,
            )
            line_no += 1
        if vat_total:
            _append_line(
                entry,
                line_no=line_no,
                account=_account(db, "391"),
                description="Hesaplanan KDV",
                credit=vat_total,
            )
    else:
        for item, amount in _line_amounts(document, line_items):
            description = item.description if item else "Belge gideri"
            _append_line(
                entry,
                line_no=line_no,
                account=_account(db, _classify_expense_account(description)),
                description=description,
                debit=amount,
                document_line_item_id=item.id if item else None,
            )
            line_no += 1
        if vat_total:
            _append_line(
                entry,
                line_no=line_no,
                account=_account(db, "191"),
                description="İndirilecek KDV",
                debit=vat_total,
            )
            line_no += 1
        _append_line(
            entry,
            line_no=line_no,
            account=_counterparty_account_for_flow(db, document, flow),
            description=document.document_number or "Alış belgesi cari borç",
            credit=grand_total,
            counterparty_id=document.counterparty_id,
        )

    entry.total_debit = _money(sum((line.debit for line in entry.lines), Decimal("0.00")))
    entry.total_credit = _money(sum((line.credit for line in entry.lines), Decimal("0.00")))
    return entry


def backfill_approved_document_entries(db: Session) -> int:
    approved_status = db.scalar(select(DocumentStatus).where(DocumentStatus.code == "approved"))
    if not approved_status:
        return 0
    rows = db.scalars(
        select(Document).where(Document.document_status_id == approved_status.id).order_by(Document.id.asc())
    ).all()
    created_or_updated = 0
    for document in rows:
        entry = build_document_accounting_entry(db, document)
        if entry:
            created_or_updated += 1
    return created_or_updated
