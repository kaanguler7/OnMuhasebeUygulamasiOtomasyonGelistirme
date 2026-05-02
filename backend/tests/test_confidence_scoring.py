from decimal import Decimal

from app.schemas.document import DocumentExtractionSchema, LineItemSchema
from app.services.confidence import REVIEW_THRESHOLD, score_document_confidence
from app.services.ocr import _estimate_text_quality_confidence


def test_confidence_score_approves_high_quality_document() -> None:
    extraction = DocumentExtractionSchema(
        document_type="invoice",
        issue_date="2026-04-21",
        document_number="FAT-2026-0042",
        seller_name="ABC GIDA LTD",
        seller_tax_id="1234567890",
        currency="TRY",
        subtotal=Decimal("100.00"),
        vat_total=Decimal("20.00"),
        grand_total=Decimal("120.00"),
        line_items=[LineItemSchema(description="Ürün", line_total=Decimal("100.00"))],
        confidence_score=Decimal("0.94"),
    )

    breakdown = score_document_confidence(
        extraction,
        ocr_confidence=Decimal("0.92"),
        counterparty_match_code="exact_tax_id",
    )

    assert breakdown.final_score >= Decimal("0.85")
    assert breakdown.recommendation == "approve"
    assert {component.code for component in breakdown.components} == {
        "provider_self_assessment",
        "ocr_quality",
        "core_fields",
        "financial_consistency",
        "counterparty_match",
    }


def test_confidence_score_needs_review_when_core_fields_missing() -> None:
    extraction = DocumentExtractionSchema(
        document_type="receipt",
        seller_name="XYZ MARKET",
        currency="TRY",
        confidence_score=Decimal("0.90"),
    )

    breakdown = score_document_confidence(
        extraction,
        ocr_confidence=Decimal("0.78"),
        counterparty_match_code="created_from_document",
    )

    assert breakdown.final_score < REVIEW_THRESHOLD
    assert breakdown.recommendation == "needs_review"
    assert "temel alanları eksik" in (breakdown.summary or "").lower()


def test_confidence_score_caps_when_totals_are_inconsistent() -> None:
    extraction = DocumentExtractionSchema(
        document_type="invoice",
        issue_date="2026-04-21",
        document_number="FAT-2026-0043",
        seller_name="ABC GIDA LTD",
        seller_tax_id="1234567890",
        currency="TRY",
        subtotal=Decimal("100.00"),
        vat_total=Decimal("20.00"),
        grand_total=Decimal("135.00"),
        line_items=[LineItemSchema(description="Ürün", line_total=Decimal("100.00"))],
        confidence_score=Decimal("0.97"),
    )

    breakdown = score_document_confidence(
        extraction,
        ocr_confidence=Decimal("0.95"),
        counterparty_match_code="exact_tax_id",
    )

    assert breakdown.final_score <= Decimal("0.69")
    assert breakdown.recommendation == "needs_review"
    consistency_component = next(
        component for component in breakdown.components if component.code == "financial_consistency"
    )
    assert consistency_component.score < Decimal("0.70")


def test_estimated_ocr_confidence_rewards_richer_text() -> None:
    short_text_score = _estimate_text_quality_confidence("TOPLAM 120,00")
    rich_text_score = _estimate_text_quality_confidence(
        "BELGE NO: FIS-1001\n"
        "TARIH: 21.04.2026\n"
        "SATICI: ABC GIDA LTD\n"
        "VKN: 1234567890\n"
        "ARA TOPLAM: 100,00\n"
        "KDV: 20,00\n"
        "GENEL TOPLAM: 120,00\n"
        "ODEME: KART\n"
    )

    assert rich_text_score > short_text_score
    assert rich_text_score <= Decimal("0.85")
