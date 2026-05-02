from decimal import Decimal, ROUND_HALF_UP

from app.schemas.document import (
    ConfidenceBreakdownSchema,
    ConfidenceComponentSchema,
    DocumentExtractionSchema,
)


REVIEW_THRESHOLD = Decimal("0.80")
_ZERO = Decimal("0.00")
_ONE = Decimal("1.00")
_MAX_VISIBLE_SCORE = Decimal("0.99")
_QUANTIZER = Decimal("0.01")


def _to_decimal(value: Decimal | float | int | str | None) -> Decimal:
    if value is None:
        return _ZERO
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _clamp_score(value: Decimal | float | int | str | None) -> Decimal:
    score = _to_decimal(value)
    if score < _ZERO:
        score = _ZERO
    if score > _ONE:
        score = _ONE
    return score


def _quantize_score(value: Decimal) -> Decimal:
    score = value.quantize(_QUANTIZER, rounding=ROUND_HALF_UP)
    if score < _ZERO:
        return _ZERO
    if score > _MAX_VISIBLE_SCORE:
        return _MAX_VISIBLE_SCORE
    return score


def _score_status(score: Decimal) -> str:
    if score >= Decimal("0.85"):
        return "good"
    if score >= Decimal("0.65"):
        return "warning"
    return "critical"


def _build_component(
    *,
    code: str,
    label: str,
    score: Decimal | float | int | str | None,
    weight: Decimal,
    summary: str,
) -> ConfidenceComponentSchema:
    component_score = _quantize_score(_clamp_score(score))
    return ConfidenceComponentSchema(
        code=code,
        label=label,
        score=component_score,
        weight=weight,
        weighted_score=_quantize_score(component_score * weight),
        status=_score_status(component_score),
        summary=summary,
    )


def _is_close(left: Decimal, right: Decimal, tolerance: Decimal = Decimal("0.05")) -> bool:
    return abs(left - right) <= tolerance


def _score_provider_self_assessment(extraction: DocumentExtractionSchema) -> ConfidenceComponentSchema:
    provider_score = _clamp_score(extraction.confidence_score)
    return _build_component(
        code="provider_self_assessment",
        label="Model güveni",
        score=provider_score,
        weight=Decimal("0.12"),
        summary=f"AI çıkarımı kendi iç değerlendirmesinde %{int(provider_score * 100)} güven bildirdi.",
    )


def _score_ocr_quality(ocr_confidence: Decimal | float | int | str | None) -> ConfidenceComponentSchema:
    score = _clamp_score(ocr_confidence)
    if score >= Decimal("0.85"):
        summary = "Okuma kalitesi yüksek görünüyor."
    elif score >= Decimal("0.65"):
        summary = "OCR okunabilir ama bazı satırlarda hata olabilir."
    else:
        summary = "OCR kalitesi düşük; metin satırları güven vermiyor."
    return _build_component(
        code="ocr_quality",
        label="OCR kalitesi",
        score=score,
        weight=Decimal("0.18"),
        summary=summary,
    )


def _score_core_fields(extraction: DocumentExtractionSchema) -> ConfidenceComponentSchema:
    required_fields = [
        ("issue_date", "belge tarihi", Decimal("0.16")),
        ("document_number", "belge no", Decimal("0.14")),
        ("seller_name", "satıcı unvanı", Decimal("0.16")),
        ("seller_tax_id", "vergi no", Decimal("0.12")),
        ("grand_total", "genel toplam", Decimal("0.18")),
        ("vat_total", "KDV toplamı", Decimal("0.12")),
        ("subtotal", "ara toplam", Decimal("0.12")),
    ]
    score = _ZERO
    found_labels: list[str] = []
    missing_labels: list[str] = []
    for key, label, weight in required_fields:
        value = getattr(extraction, key)
        if value is None or value == "":
            missing_labels.append(label)
            continue
        score += weight
        found_labels.append(label)

    if not missing_labels:
        summary = "Temel muhasebe alanlarının tamamı bulundu."
    else:
        missing_text = ", ".join(missing_labels[:3])
        summary = f"{len(found_labels)}/{len(required_fields)} temel alan bulundu. Eksik: {missing_text}."

    return _build_component(
        code="core_fields",
        label="Alan tamlığı",
        score=min(score, _ONE),
        weight=Decimal("0.28"),
        summary=summary,
    )


def _score_financial_consistency(extraction: DocumentExtractionSchema) -> ConfidenceComponentSchema:
    score = _ZERO
    notes: list[str] = []

    subtotal = extraction.subtotal
    vat_total = extraction.vat_total
    grand_total = extraction.grand_total

    if grand_total is not None:
        score += Decimal("0.20")
        notes.append("Genel toplam mevcut.")
    else:
        notes.append("Genel toplam eksik.")

    if subtotal is not None and vat_total is not None and grand_total is not None:
        if _is_close(subtotal + vat_total, grand_total):
            score += Decimal("0.45")
            notes.append("Ara toplam + KDV = genel toplam.")
        else:
            score += Decimal("0.10")
            notes.append("Toplam alanları birbiriyle uyuşmuyor.")
    elif grand_total is not None and (subtotal is not None or vat_total is not None):
        score += Decimal("0.18")
        notes.append("Toplam alanları kısmen bulundu.")
    else:
        notes.append("Tutar alanları eksik.")

    line_totals = [item.line_total for item in extraction.line_items if item.line_total is not None]
    if line_totals:
        line_sum = sum(line_totals, Decimal("0.00"))
        target_total = subtotal if subtotal is not None else grand_total
        if target_total is not None and _is_close(line_sum, target_total, Decimal("1.00")):
            score += Decimal("0.35")
            notes.append("Satır toplamları belge tutarıyla uyumlu.")
        elif target_total is not None and line_sum > Decimal("0.00"):
            score += Decimal("0.18")
            notes.append("Satır toplamları kısmen uyumlu.")
        else:
            score += Decimal("0.10")
            notes.append("Satır toplamları doğrulanamadı.")
    else:
        score += Decimal("0.15") if extraction.document_type == "receipt" else Decimal("0.05")
        notes.append("Kalem detayı yok.")

    if any(str(warning).startswith("Ara toplam") for warning in extraction.warnings):
        score -= Decimal("0.08")
        notes.append("Ara toplam sistem tarafından türetildi.")

    return _build_component(
        code="financial_consistency",
        label="Tutar tutarlılığı",
        score=max(score, _ZERO),
        weight=Decimal("0.24"),
        summary=" ".join(notes),
    )


def _score_counterparty_match(counterparty_match_code: str) -> ConfidenceComponentSchema:
    scores = {
        "exact_tax_id": Decimal("1.00"),
        "exact_name": Decimal("0.86"),
        "created_from_document": Decimal("0.62"),
        "missing_identity": Decimal("0.24"),
    }
    summaries = {
        "exact_tax_id": "Cari eşleşmesi vergi numarası üzerinden doğrulandı.",
        "exact_name": "Cari eşleşmesi unvan üzerinden bulundu.",
        "created_from_document": "Cari sistemde yoktu; belge bilgilerinden yeni kart oluşturuldu.",
        "missing_identity": "Satıcı bilgisi yetersiz olduğu için cari doğrulaması yapılamadı.",
    }
    return _build_component(
        code="counterparty_match",
        label="Cari eşleşmesi",
        score=scores.get(counterparty_match_code, Decimal("0.24")),
        weight=Decimal("0.18"),
        summary=summaries.get(counterparty_match_code, summaries["missing_identity"]),
    )


def _apply_score_caps(
    extraction: DocumentExtractionSchema,
    raw_score: Decimal,
    counterparty_match_code: str,
) -> tuple[Decimal, list[str]]:
    capped_score = raw_score
    cap_messages: list[str] = []
    provider_score = _clamp_score(extraction.confidence_score)

    if not extraction.issue_date or extraction.grand_total is None:
        capped_score = min(capped_score, Decimal("0.74"))
        cap_messages.append("Belgenin temel alanları eksik olduğu için skor sınırlandı.")

    if provider_score < Decimal("0.70"):
        capped_score = min(capped_score, Decimal("0.78"))
        cap_messages.append("Model çıkarımı düşük güven bildirdiği için manuel kontrol önerildi.")

    if (
        extraction.subtotal is not None
        and extraction.vat_total is not None
        and extraction.grand_total is not None
        and not _is_close(extraction.subtotal + extraction.vat_total, extraction.grand_total)
    ):
        capped_score = min(capped_score, Decimal("0.69"))
        cap_messages.append("Tutar alanları tutarsız olduğu için manuel kontrol önerildi.")

    if any(str(warning).startswith("Ara toplam") for warning in extraction.warnings):
        capped_score = min(capped_score, Decimal("0.86"))
        cap_messages.append("Ara toplam belge üzerinde net bulunmadığı için skor temkinli tutuldu.")

    if counterparty_match_code == "missing_identity":
        capped_score = min(capped_score, Decimal("0.76"))
        cap_messages.append("Satıcı kimliği zayıf olduğu için skor düşürüldü.")

    return capped_score, cap_messages


def score_document_confidence(
    extraction: DocumentExtractionSchema,
    *,
    ocr_confidence: Decimal | float | int | str | None,
    counterparty_match_code: str,
) -> ConfidenceBreakdownSchema:
    components = [
        _score_provider_self_assessment(extraction),
        _score_ocr_quality(ocr_confidence),
        _score_core_fields(extraction),
        _score_financial_consistency(extraction),
        _score_counterparty_match(counterparty_match_code),
    ]

    raw_score = _quantize_score(sum(component.weighted_score for component in components))
    final_score, cap_messages = _apply_score_caps(extraction, raw_score, counterparty_match_code)
    final_score = _quantize_score(final_score)

    recommendation = "approve" if final_score >= REVIEW_THRESHOLD else "needs_review"
    if cap_messages:
        summary = " ".join(cap_messages)
    elif recommendation == "approve":
        summary = "Belge otomatik işleme için yeterli güvene sahip."
    else:
        summary = "Belge manuel kontrol gerektiriyor."

    return ConfidenceBreakdownSchema(
        final_score=final_score,
        review_threshold=REVIEW_THRESHOLD,
        recommendation=recommendation,
        summary=summary,
        components=components,
    )
