import base64
import json
from abc import ABC, abstractmethod
from decimal import Decimal
from pathlib import Path

import httpx

from app.core.config import get_settings


class OCRProvider(ABC):
    provider_name: str

    @abstractmethod
    def extract(self, file_path: str) -> dict:
        raise NotImplementedError


class MockOCRProvider(OCRProvider):
    provider_name = "mock"

    def extract(self, file_path: str) -> dict:
        name = Path(file_path).stem.replace("_", " ").upper()
        text = (
            f"BELGE NO: {name[:12] or 'ABC123'}\n"
            "TARIH: 02.03.2026\n"
            "SATICI: ABC TEDARIK LTD\n"
            "VKN: 1234567890\n"
            "ARA TOPLAM: 1000,00\n"
            "KDV: 200,00\n"
            "GENEL TOPLAM: 1200,00\n"
            "ODEME: KART\n"
        )
        return {
            "plain_text": text,
            "avg_confidence": Decimal("0.93"),
            "structured": {"source": "mock", "pages": [{"text": text}]},
        }


class PaddleOCRProvider(OCRProvider):
    provider_name = "paddleocr"

    def extract(self, file_path: str) -> dict:
        try:
            from paddleocr import PaddleOCR  # type: ignore
        except ImportError:
            return MockOCRProvider().extract(file_path)

        ocr = PaddleOCR(use_angle_cls=True, lang="tr")
        result = ocr.ocr(file_path, cls=True)
        lines: list[str] = []
        confidences: list[float] = []
        for page in result:
            for item in page:
                _, (text, confidence) = item
                lines.append(text)
                confidences.append(confidence)

        avg = sum(confidences) / len(confidences) if confidences else 0.0
        return {
            "plain_text": "\n".join(lines),
            "avg_confidence": Decimal(str(round(avg, 2))),
            "structured": {"source": "paddleocr", "raw": result},
        }


class MistralOCRProvider(OCRProvider):
    provider_name = "mistral_ocr_2"

    def extract(self, file_path: str) -> dict:
        settings = get_settings()
        if not settings.mistral_api_key:
            return MockOCRProvider().extract(file_path)

        file_bytes = Path(file_path).read_bytes()
        headers = {"Authorization": f"Bearer {settings.mistral_api_key}"}
        files = {"file": (Path(file_path).name, file_bytes)}
        with httpx.Client(timeout=60.0) as client:
            response = client.post("https://api.mistral.ai/v1/ocr", headers=headers, files=files)
            response.raise_for_status()
            payload = response.json()

        text = "\n".join(page.get("markdown", "") for page in payload.get("pages", []))
        return {
            "plain_text": text,
            "avg_confidence": Decimal("0.90"),
            "structured": payload,
        }


class OpenAIVisionOCRProvider(OCRProvider):
    provider_name = "openai_vision"

    def extract(self, file_path: str) -> dict:
        settings = get_settings()
        if not settings.openai_api_key:
            return MockOCRProvider().extract(file_path)

        path = Path(file_path)
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            if settings.mistral_api_key:
                return MistralOCRProvider().extract(file_path)
            return PaddleOCRProvider().extract(file_path)

        mime_type = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
        }.get(suffix)
        if not mime_type:
            return MockOCRProvider().extract(file_path)

        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        prompt = (
            "You are a precise OCR engine for Turkish receipts and invoices. "
            "Read the attached document exactly as written. "
            "Return only the visible text, line by line. "
            "Do not normalize values, do not translate, do not add labels, and do not invent missing text."
        )
        payload = {
            "model": settings.openai_model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime_type};base64,{encoded}"},
                        },
                    ],
                }
            ],
            "temperature": 0,
            "max_tokens": 1200,
        }
        headers = {
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=90.0) as client:
            response = client.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            raw = response.json()

        text = raw["choices"][0]["message"]["content"].strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines:
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        return {
            "plain_text": text,
            "avg_confidence": Decimal("0.96"),
            "structured": raw,
        }


def get_ocr_provider() -> OCRProvider:
    settings = get_settings()
    providers: dict[str, OCRProvider] = {
        "mock": MockOCRProvider(),
        "openai_vision": OpenAIVisionOCRProvider(),
        "paddleocr": PaddleOCRProvider(),
        "mistral_ocr_2": MistralOCRProvider(),
    }
    if settings.ocr_provider == "mock" and settings.openai_api_key and settings.llm_provider == "openai":
        return providers["openai_vision"]
    return providers.get(settings.ocr_provider, MockOCRProvider())


def serialize_structured_ocr(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False, default=str)
