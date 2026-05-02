import json
import re
from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal

import httpx

from app.core.config import get_settings
from app.schemas.document import DocumentExtractionSchema, LineItemSchema
from app.services.document_flow import normalize_business_flow


def _extract_decimal(text: str, label: str) -> Decimal | None:
    pattern = rf"{label}\s*[:\-]?\s*([\d\.,]+)"
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        return None
    normalized = match.group(1).replace(".", "").replace(",", ".")
    try:
        return Decimal(normalized)
    except Exception:
        return None


def _extract_field(text: str, label: str) -> str | None:
    pattern = rf"{label}\s*[:\-]?\s*(.+)"
    match = re.search(pattern, text, re.IGNORECASE)
    return match.group(1).splitlines()[0].strip() if match else None


def _extract_first_field(text: str, labels: tuple[str, ...]) -> str | None:
    for label in labels:
        value = _extract_field(text, label)
        if value:
            return value
    return None


def _infer_business_flow_from_text(ocr_text: str, document_type: str, buyer_name: str | None) -> str:
    upper = ocr_text.upper()
    income_keywords = (
        "ALICI",
        "MUSTERI",
        "MUSTERI UNVAN",
        "FATURA EDILEN",
        "SAYIN",
        "SATIS FATURASI",
    )
    expense_keywords = ("YAZARKASA", "POS", "TEDARIK", "TEDARIKCI", "MASRAF", "GIDER")

    if document_type == "receipt":
        return "expense"
    if buyer_name and document_type == "invoice":
        return "income"
    if any(keyword in upper for keyword in income_keywords) and document_type == "invoice":
        return "income"
    if any(keyword in upper for keyword in expense_keywords):
        return "expense"
    return "expense"


class LLMProvider(ABC):
    provider_name: str
    model_name: str

    @abstractmethod
    def extract(self, ocr_text: str) -> tuple[DocumentExtractionSchema, dict]:
        raise NotImplementedError


def _document_extraction_schema() -> dict:
    line_item_schema = {
        "type": "object",
        "properties": {
            "description": {"type": "string"},
            "quantity": {"type": ["number", "null"]},
            "unit_price": {"type": ["number", "null"]},
            "vat_rate": {"type": ["number", "null"]},
            "line_total": {"type": ["number", "null"]},
        },
        "required": ["description", "quantity", "unit_price", "vat_rate", "line_total"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {
            "document_type": {"type": "string"},
            "business_flow": {"type": "string"},
            "issue_date": {"type": ["string", "null"]},
            "document_number": {"type": ["string", "null"]},
            "seller_name": {"type": ["string", "null"]},
            "seller_tax_id": {"type": ["string", "null"]},
            "counterparty_name": {"type": ["string", "null"]},
            "counterparty_tax_id": {"type": ["string", "null"]},
            "currency": {"type": "string"},
            "subtotal": {"type": ["number", "null"]},
            "vat_total": {"type": ["number", "null"]},
            "grand_total": {"type": ["number", "null"]},
            "payment_method": {"type": ["string", "null"]},
            "due_date": {"type": ["string", "null"]},
            "notes": {"type": ["string", "null"]},
            "line_items": {"type": "array", "items": line_item_schema},
            "confidence_score": {"type": "number"},
            "warnings": {"type": "array", "items": {"type": "string"}},
        },
        "required": [
            "document_type",
            "business_flow",
            "issue_date",
            "document_number",
            "seller_name",
            "seller_tax_id",
            "counterparty_name",
            "counterparty_tax_id",
            "currency",
            "subtotal",
            "vat_total",
            "grand_total",
            "payment_method",
            "due_date",
            "notes",
            "line_items",
            "confidence_score",
            "warnings",
        ],
        "additionalProperties": False,
    }


def _raise_http_error(provider_name: str, response: httpx.Response) -> None:
    try:
        detail = response.json()
    except Exception:
        detail = response.text
    raise RuntimeError(
        f"{provider_name} request failed with status {response.status_code}: {detail}"
    )


def _document_extraction_messages(ocr_text: str) -> list[dict[str, str]]:
    return [
        {
            "role": "system",
            "content": (
                "Sen Turkce fis, fatura ve irsaliye extraction motorususun. "
                "Sadece verilen JSON semasina uygun cikti don. "
                "Tarih formatini YYYY-MM-DD kullan, bulunamayan alanlari null yap. "
                "Turkce belge ipuclari: "
                "FIS NO, FIS, BELGE NO veya NO alanlari document_number olabilir. "
                "TOP, TOPLAM, GENEL TOPLAM grand_total olarak yorumlanabilir. "
                "KDV vat_total alanidir. "
                "VKN, V.D., VD, VERGI NO seller_tax_id olabilir. "
                "seller_name belgenin duzenleyeni olan firmadir. "
                "counterparty_name muhasebede cari olarak acilacak karsi taraftir. "
                "Alis faturasi, fis veya tedarikci belgesinde counterparty_name genelde seller_name ile aynidir. "
                "Satis faturasinda seller_name belgeyi duzenleyen firmadir, counterparty_name ise alici veya musteridir. "
                "business_flow alanina gider belgeleri icin expense, satis belgeleri icin income yaz. "
                "Fislerde satirlar urun kalemi olabilir; ICECEK, YIYECEK gibi satirlari kalem olarak kullan. "
                "Belge tipi fis ise document_type=receipt, fatura ise invoice, irsaliye ise delivery_note don. "
                "Para birimi icin ISO kodu kullan: TL veya Turk Lirasi gorursen TRY don, dolar gorursen USD, euro gorursen EUR."
            ),
        },
        {"role": "user", "content": f"OCR metni:\n{ocr_text}"},
    ]


class HeuristicLLMProvider(LLMProvider):
    provider_name = "heuristic"
    model_name = "rules-v1"

    def extract(self, ocr_text: str) -> tuple[DocumentExtractionSchema, dict]:
        issue_date = None
        raw_date = _extract_field(ocr_text, "TARIH")
        if raw_date:
            for fmt in ("%d.%m.%Y", "%d/%m/%Y", "%Y-%m-%d"):
                try:
                    issue_date = datetime.strptime(raw_date, fmt).date()
                    break
                except ValueError:
                    continue

        subtotal = _extract_decimal(ocr_text, "ARA TOPLAM")
        vat_total = _extract_decimal(ocr_text, "KDV")
        grand_total = _extract_decimal(ocr_text, "GENEL TOPLAM")
        doc_type = "invoice" if "FATURA" in ocr_text.upper() else "receipt"
        seller_name = _extract_first_field(ocr_text, ("SATICI", "FIRMA", "UNVAN"))
        seller_tax_id = _extract_first_field(ocr_text, ("VKN", "VERGI NO", "VD"))
        buyer_name = _extract_first_field(
            ocr_text,
            ("ALICI", "MUSTERI", "MUSTERI UNVAN", "FATURA EDILEN", "SAYIN"),
        )
        buyer_tax_id = _extract_first_field(
            ocr_text,
            ("ALICI VKN", "MUSTERI VKN", "ALICI VERGI NO", "MUSTERI VERGI NO"),
        )
        business_flow = _infer_business_flow_from_text(ocr_text, doc_type, buyer_name)
        counterparty_name = buyer_name if business_flow == "income" and buyer_name else seller_name
        counterparty_tax_id = buyer_tax_id if business_flow == "income" and buyer_tax_id else seller_tax_id
        confidence = Decimal("0.88")
        warnings: list[str] = []
        if not grand_total:
            confidence -= Decimal("0.20")
            warnings.append("Genel toplam bulunamadı.")
        if subtotal and vat_total and grand_total and subtotal + vat_total != grand_total:
            confidence -= Decimal("0.10")
            warnings.append("KDV toplamı tutarsız.")

        data = DocumentExtractionSchema(
            document_type=doc_type,
            business_flow=business_flow,
            issue_date=issue_date,
            document_number=_extract_field(ocr_text, "BELGE NO"),
            seller_name=seller_name,
            seller_tax_id=seller_tax_id,
            counterparty_name=counterparty_name,
            counterparty_tax_id=counterparty_tax_id,
            currency="TRY",
            subtotal=subtotal,
            vat_total=vat_total,
            grand_total=grand_total,
            payment_method=_extract_field(ocr_text, "ODEME"),
            notes="Kurallı veri çıkarma",
            line_items=[
                LineItemSchema(description="Otomatik oluşturulan satır", line_total=grand_total)
            ]
            if grand_total
            else [],
            confidence_score=max(confidence, Decimal("0.10")),
            warnings=warnings,
        )
        return data, {"source": "heuristic", "warnings": warnings}


class MistralLLMProvider(LLMProvider):
    provider_name = "mistral"

    def __init__(self) -> None:
        settings = get_settings()
        self.model_name = settings.mistral_model

    def extract(self, ocr_text: str) -> tuple[DocumentExtractionSchema, dict]:
        settings = get_settings()
        if not settings.mistral_api_key:
            raise RuntimeError("Mistral LLM secili ancak Mistral API anahtari ayarlanmamis.")

        payload = {
            "model": self.model_name,
            "messages": _document_extraction_messages(ocr_text),
            "response_format": {"type": "json_schema", "json_schema": _document_extraction_schema()},
            "temperature": 0,
        }
        headers = {"Authorization": f"Bearer {settings.mistral_api_key}"}
        with httpx.Client(timeout=60.0) as client:
            response = client.post(
                "https://api.mistral.ai/v1/chat/completions",
                headers=headers,
                json=payload,
            )
            if response.is_error:
                _raise_http_error("Mistral LLM", response)
            raw = response.json()

        content = raw["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        parsed["business_flow"] = normalize_business_flow(parsed.get("business_flow"))
        return DocumentExtractionSchema(**parsed), raw


class OpenAILLMProvider(LLMProvider):
    provider_name = "openai"

    def __init__(self) -> None:
        settings = get_settings()
        self.model_name = settings.openai_model

    def extract(self, ocr_text: str) -> tuple[DocumentExtractionSchema, dict]:
        settings = get_settings()
        if not settings.openai_api_key:
            raise RuntimeError("OpenAI LLM secili ancak OpenAI API anahtari ayarlanmamis.")

        payload = {
            "model": self.model_name,
            "messages": _document_extraction_messages(ocr_text),
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "document_extraction",
                    "strict": True,
                    "schema": _document_extraction_schema(),
                },
            },
            "temperature": 0,
        }
        headers = {
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=60.0) as client:
            response = client.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json=payload,
            )
            if response.is_error:
                _raise_http_error("OpenAI LLM", response)
            raw = response.json()

        content = raw["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        parsed["business_flow"] = normalize_business_flow(parsed.get("business_flow"))
        return DocumentExtractionSchema(**parsed), raw


def get_llm_provider() -> LLMProvider:
    settings = get_settings()
    providers: dict[str, LLMProvider] = {
        "heuristic": HeuristicLLMProvider(),
        "openai": OpenAILLMProvider(),
        "mistral": MistralLLMProvider(),
    }
    return providers.get(settings.llm_provider, HeuristicLLMProvider())
