from app.core.config import get_settings
from app.services.llm import OpenAILLMProvider, _document_extraction_schema, get_llm_provider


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

    extraction, raw_response = OpenAILLMProvider().extract(
        "FATURA\nTARIH: 10.03.2026\nBELGE NO: A-1\nGENEL TOPLAM: 1200,00"
    )

    assert isinstance(raw_response, dict)
    assert raw_response["source"] == "heuristic"
    assert extraction.document_type == "invoice"
    get_settings.cache_clear()


def test_openai_schema_marks_all_properties_as_required() -> None:
    schema = _document_extraction_schema()
    assert set(schema["required"]) == set(schema["properties"].keys())
    assert set(schema["properties"]["line_items"]["items"]["required"]) == set(
        schema["properties"]["line_items"]["items"]["properties"].keys()
    )
