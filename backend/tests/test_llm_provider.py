from app.core.config import get_settings
from app.services.llm import HeuristicLLMProvider, OpenAILLMProvider, _document_extraction_schema, get_llm_provider


def test_openai_provider_selected_when_configured(monkeypatch) -> None:
    monkeypatch.setenv("ONMUHASEBE_LLM_PROVIDER", "openai")
    monkeypatch.setenv("ONMUHASEBE_OPENAI_MODEL", "gpt-4o-mini")
    get_settings.cache_clear()

    provider = get_llm_provider()

    assert isinstance(provider, OpenAILLMProvider)
    assert provider.model_name == "gpt-4o-mini"
    get_settings.cache_clear()


def test_openai_provider_falls_back_without_api_key(monkeypatch) -> None:
    monkeypatch.setenv("ONMUHASEBE_LLM_PROVIDER", "openai")
    monkeypatch.setenv("ONMUHASEBE_OPENAI_API_KEY", "")
    get_settings.cache_clear()

    try:
        OpenAILLMProvider().extract("FATURA\nTARIH: 10.03.2026\nBELGE NO: A-1\nGENEL TOPLAM: 1200,00")
    except RuntimeError as exc:
        assert "OpenAI API anahtari" in str(exc)
    else:
        raise AssertionError("OpenAI anahtari yokken acik hata bekleniyordu.")

    get_settings.cache_clear()


def test_openai_schema_marks_all_properties_as_required() -> None:
    schema = _document_extraction_schema()
    assert set(schema["required"]) == set(schema["properties"].keys())
    assert set(schema["properties"]["line_items"]["items"]["required"]) == set(
        schema["properties"]["line_items"]["items"]["properties"].keys()
    )


def test_heuristic_provider_detects_sales_invoice_as_income() -> None:
    extraction, _ = HeuristicLLMProvider().extract(
        "\n".join(
            [
                "FATURA",
                "TARIH: 10.03.2026",
                "BELGE NO: SAT-001",
                "SATICI: DEMO SIRKET LTD",
                "VKN: 1111111111",
                "ALICI: OMEGA TICARET AS",
                "ALICI VKN: 2222222222",
                "ARA TOPLAM: 1000,00",
                "KDV: 200,00",
                "GENEL TOPLAM: 1200,00",
            ]
        )
    )

    assert extraction.document_type == "invoice"
    assert extraction.business_flow == "income"
    assert extraction.counterparty_name == "OMEGA TICARET AS"
    assert extraction.counterparty_tax_id == "2222222222"
