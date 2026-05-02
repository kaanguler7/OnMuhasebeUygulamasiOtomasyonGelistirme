from __future__ import annotations

from app.schemas.document import DocumentExtractionSchema


_FLOW_ALIASES = {
    "income": "income",
    "gelir": "income",
    "revenue": "income",
    "sales": "income",
    "sale": "income",
    "customer": "income",
    "outgoing": "income",
    "expense": "expense",
    "gider": "expense",
    "purchase": "expense",
    "vendor": "expense",
    "supplier": "expense",
    "incoming": "expense",
}


def normalize_business_flow(raw_value: str | None) -> str:
    if not raw_value:
        return "expense"
    normalized = raw_value.strip().lower().replace("-", "_").replace(" ", "_")
    return _FLOW_ALIASES.get(normalized, "expense")


def counterparty_type_code_for_flow(flow: str | None) -> str:
    return "customer" if normalize_business_flow(flow) == "income" else "vendor"


def movement_direction_code_for_flow(flow: str | None) -> str:
    return "credit" if normalize_business_flow(flow) == "income" else "debit"


def merge_counterparty_type_code(current_code: str | None, desired_code: str) -> str:
    if current_code in {None, "", desired_code}:
        return desired_code
    if current_code == "mixed" or desired_code == "mixed":
        return "mixed"
    if current_code in {"customer", "vendor"} and desired_code in {"customer", "vendor"}:
        return "mixed" if current_code != desired_code else desired_code
    return desired_code


def resolve_counterparty_identity(
    extraction: DocumentExtractionSchema,
) -> tuple[str | None, str | None]:
    counterparty_name = extraction.counterparty_name or extraction.seller_name
    counterparty_tax_id = extraction.counterparty_tax_id or extraction.seller_tax_id
    return counterparty_name, counterparty_tax_id


def infer_business_flow(
    *,
    extraction: DocumentExtractionSchema | None = None,
    movement_direction: str | None = None,
    counterparty_type: str | None = None,
    document_type: str | None = None,
) -> str:
    if extraction is not None:
        flow = normalize_business_flow(extraction.business_flow)
        if flow in {"income", "expense"}:
            return flow

    if movement_direction == "credit":
        return "income"
    if movement_direction == "debit":
        return "expense"

    if counterparty_type == "customer":
        return "income"
    if counterparty_type == "vendor":
        return "expense"

    if document_type == "receipt":
        return "expense"
    if document_type == "delivery_note":
        return "expense"
    return "expense"
