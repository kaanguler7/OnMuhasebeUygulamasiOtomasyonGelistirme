from decimal import Decimal

from app.schemas.document import DocumentExtractionSchema
from app.services.extraction import _normalize_currency_code, _normalize_extraction


def test_normalize_extraction_infers_subtotal_when_missing() -> None:
    extraction = DocumentExtractionSchema(
        document_type="receipt",
        currency="TRY",
        grand_total=Decimal("160.00"),
        vat_total=Decimal("11.85"),
        confidence_score=Decimal("0.95"),
    )

    _normalize_extraction(extraction)

    assert extraction.currency == "TL"
    assert extraction.subtotal == Decimal("148.15")
    assert "Ara toplam, genel toplam ve KDV kullanılarak hesaplandı." in extraction.warnings


def test_normalize_extraction_corrects_equal_subtotal_and_grand_total() -> None:
    extraction = DocumentExtractionSchema(
        document_type="receipt",
        currency="TRY",
        subtotal=Decimal("160.00"),
        grand_total=Decimal("160.00"),
        vat_total=Decimal("11.85"),
        confidence_score=Decimal("0.95"),
    )

    _normalize_extraction(extraction)

    assert extraction.currency == "TL"
    assert extraction.subtotal == Decimal("148.15")
    assert "Ara toplam, genel toplam ve KDV kullanılarak düzeltildi." in extraction.warnings


def test_normalize_currency_code_maps_everything_to_tl() -> None:
    assert _normalize_currency_code("TL") == "TL"
    assert _normalize_currency_code("₺") == "TL"
    assert _normalize_currency_code("Türk Lirası") == "TL"
    assert _normalize_currency_code("USD") == "TL"
    assert _normalize_currency_code("EUR") == "TL"
    assert _normalize_currency_code(None) == "TL"


def test_document_extraction_accepts_string_null_dates() -> None:
    extraction = DocumentExtractionSchema(issue_date="null", due_date="None")

    assert extraction.issue_date is None
    assert extraction.due_date is None
