import json
from abc import ABC, abstractmethod
from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.all_models import (
    ARAPMovement,
    AccountingExportRun,
    Counterparty,
    CounterpartyType,
    Currency,
    Document,
    DocumentLineItem,
    DocumentStatus,
    MovementDirection,
)
from app.services.document_flow import infer_business_flow
from app.services.audit import record_audit_log
from app.services.reference_data import build_code_map, get_reference_id


class AccountingIntegrationError(ValueError):
    pass


def _serialize_decimal(value: Decimal | None) -> str | None:
    return str(value) if value is not None else None


def _base_document_payload(
    db: Session,
    document: Document,
    counterparty: Counterparty,
    line_items: list[DocumentLineItem],
) -> dict:
    currencies = build_code_map(db, Currency)
    counterparty_types = build_code_map(db, CounterpartyType)
    movement_directions = build_code_map(db, MovementDirection)
    movement = db.scalar(select(ARAPMovement).where(ARAPMovement.source_document_id == document.id).limit(1))
    business_flow = infer_business_flow(
        movement_direction=movement_directions.get(movement.direction_id) if movement else None,
        counterparty_type=counterparty_types.get(counterparty.counterparty_type_id),
        document_type=None,
    )
    return {
        "document_id": document.id,
        "document_number": document.document_number,
        "issue_date": document.issue_date.isoformat() if document.issue_date else None,
        "payment_due_date": document.payment_due_date.isoformat() if document.payment_due_date else None,
        "currency": currencies.get(document.currency_id, "TRY"),
        "subtotal": _serialize_decimal(document.subtotal),
        "vat_total": _serialize_decimal(document.vat_total),
        "grand_total": _serialize_decimal(document.grand_total),
        "business_flow": business_flow,
        "counterparty": {
            "id": counterparty.id,
            "legal_name": counterparty.legal_name,
            "tax_id": counterparty.tax_id,
        },
        "line_items": [
            {
                "line_no": item.line_no,
                "description": item.description,
                "quantity": _serialize_decimal(item.quantity),
                "unit_price": _serialize_decimal(item.unit_price),
                "vat_rate": _serialize_decimal(item.vat_rate),
                "line_total": _serialize_decimal(item.line_total),
            }
            for item in line_items
        ],
    }


class AccountingAdapter(ABC):
    provider_name: str

    @abstractmethod
    def build_payload(
        self,
        db: Session,
        document: Document,
        counterparty: Counterparty,
        line_items: list[DocumentLineItem],
    ) -> dict:
        raise NotImplementedError

    def build_response(self, document: Document) -> dict:
        settings = get_settings()
        return {
            "mode": "prepared",
            "provider": self.provider_name,
            "target_base_url": settings.accounting_base_url or None,
            "company_code": settings.accounting_company_code,
            "message": "Sağlayıcı payload hazırlandı. Canlı bağlantı bu aşamada hazırlık modunda tutuluyor.",
            "external_reference": f"{self.provider_name.upper()}-{document.id}-{uuid4().hex[:8]}",
        }


class LogoAccountingAdapter(AccountingAdapter):
    provider_name = "logo"

    def build_payload(
        self,
        db: Session,
        document: Document,
        counterparty: Counterparty,
        line_items: list[DocumentLineItem],
    ) -> dict:
        settings = get_settings()
        base_payload = _base_document_payload(db, document, counterparty, line_items)
        flow = base_payload.get("business_flow")
        return {
            "connector": "logo",
            "company_code": settings.accounting_company_code,
            "sales_invoice" if flow == "income" else "purchase_invoice": {
                **base_payload,
                "source": "onmuhasebe-ai",
            },
        }


class ParasutAccountingAdapter(AccountingAdapter):
    provider_name = "parasut"

    def build_payload(
        self,
        db: Session,
        document: Document,
        counterparty: Counterparty,
        line_items: list[DocumentLineItem],
    ) -> dict:
        base_payload = _base_document_payload(db, document, counterparty, line_items)
        return {
            "data": {
                "type": "sales_invoice" if base_payload.get("business_flow") == "income" else "expense",
                "attributes": base_payload,
            }
        }


class MikroAccountingAdapter(AccountingAdapter):
    provider_name = "mikro"

    def build_payload(
        self,
        db: Session,
        document: Document,
        counterparty: Counterparty,
        line_items: list[DocumentLineItem],
    ) -> dict:
        settings = get_settings()
        base_payload = _base_document_payload(db, document, counterparty, line_items)
        return {
            "mikro": {
                "company_code": settings.accounting_company_code,
                "document": base_payload,
            }
        }


def get_accounting_adapter(provider_name: str | None = None) -> AccountingAdapter:
    settings = get_settings()
    selected_provider = provider_name or settings.accounting_provider
    providers: dict[str, AccountingAdapter] = {
        "logo": LogoAccountingAdapter(),
        "parasut": ParasutAccountingAdapter(),
        "mikro": MikroAccountingAdapter(),
    }
    adapter = providers.get(selected_provider)
    if not adapter:
        raise AccountingIntegrationError("Muhasebe entegrasyonu seçilmemiş.")
    return adapter


def export_document_to_accounting(
    db: Session,
    document_id: int,
    *,
    user_id: int | None = None,
    force: bool = False,
) -> AccountingExportRun:
    settings = get_settings()
    if settings.accounting_provider == "none":
        raise AccountingIntegrationError("Muhasebe entegrasyonu seçilmemiş.")

    document = db.get(Document, document_id)
    if not document:
        raise AccountingIntegrationError("Belge bulunamadı.")

    approved_status_id = get_reference_id(db, DocumentStatus, "approved")
    if document.document_status_id != approved_status_id:
        raise AccountingIntegrationError("Sadece onaylı belgeler muhasebeye aktarılabilir.")

    counterparty = db.get(Counterparty, document.counterparty_id) if document.counterparty_id else None
    if not counterparty:
        raise AccountingIntegrationError("Belgeye bağlı cari bulunamadı.")

    if not force:
        existing_run = db.scalar(
            select(AccountingExportRun)
            .where(
                AccountingExportRun.document_id == document.id,
                AccountingExportRun.provider_name == settings.accounting_provider,
                AccountingExportRun.status == "prepared",
            )
            .order_by(AccountingExportRun.id.desc())
        )
        if existing_run:
            return existing_run

    line_items = db.scalars(
        select(DocumentLineItem).where(DocumentLineItem.document_id == document.id).order_by(DocumentLineItem.line_no.asc())
    ).all()
    adapter = get_accounting_adapter(settings.accounting_provider)

    export_run = AccountingExportRun(
        company_id=document.company_id,
        document_id=document.id,
        provider_name=adapter.provider_name,
        status="processing",
    )
    db.add(export_run)
    db.flush()

    try:
        request_payload = adapter.build_payload(db, document, counterparty, line_items)
        response_payload = adapter.build_response(document)
        export_run.status = "prepared"
        export_run.request_payload_json = json.dumps(request_payload, ensure_ascii=False, default=str)
        export_run.response_payload_json = json.dumps(response_payload, ensure_ascii=False, default=str)
        export_run.external_reference = response_payload.get("external_reference")
        export_run.exported_at = datetime.now(UTC)
        record_audit_log(
            db,
            user_id=user_id,
            company_id=document.company_id,
            entity_name="document",
            entity_id=document.id,
            action_code="accounting_export_prepared",
            after={
                "provider_name": export_run.provider_name,
                "status": export_run.status,
                "external_reference": export_run.external_reference,
                "export_run_id": export_run.id,
            },
        )
        return export_run
    except Exception as exc:
        export_run.status = "failed"
        export_run.error_message = str(exc)
        export_run.exported_at = datetime.now(UTC)
        record_audit_log(
            db,
            user_id=user_id,
            company_id=document.company_id,
            entity_name="document",
            entity_id=document.id,
            action_code="accounting_export_failed",
            after={
                "provider_name": export_run.provider_name,
                "status": export_run.status,
                "error": str(exc),
                "export_run_id": export_run.id,
            },
        )
        raise AccountingIntegrationError(str(exc)) from exc


def auto_export_document_if_enabled(
    db: Session,
    document_id: int,
    *,
    user_id: int | None = None,
) -> AccountingExportRun | None:
    settings = get_settings()
    if not settings.accounting_auto_export or settings.accounting_provider == "none":
        return None
    try:
        return export_document_to_accounting(db, document_id, user_id=user_id, force=False)
    except AccountingIntegrationError:
        return None
