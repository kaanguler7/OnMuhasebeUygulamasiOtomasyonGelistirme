from app.core.config import get_settings
from app.services.ocr import OpenAIVisionOCRProvider, get_ocr_provider


def test_openai_ocr_provider_selected_when_configured(monkeypatch) -> None:
    monkeypatch.setenv("ONMUHASEBE_OCR_PROVIDER", "openai_vision")
    get_settings.cache_clear()

    provider = get_ocr_provider()

    assert isinstance(provider, OpenAIVisionOCRProvider)
    get_settings.cache_clear()


def test_openai_ocr_provider_raises_without_api_key(monkeypatch) -> None:
    monkeypatch.setenv("ONMUHASEBE_OCR_PROVIDER", "openai_vision")
    monkeypatch.setenv("ONMUHASEBE_OPENAI_API_KEY", "")
    get_settings.cache_clear()

    try:
        OpenAIVisionOCRProvider().extract("receipt.jpg")
    except RuntimeError as exc:
        assert "OpenAI API anahtari" in str(exc)
    else:
        raise AssertionError("OpenAI OCR anahtari yokken acik hata bekleniyordu.")

    get_settings.cache_clear()
