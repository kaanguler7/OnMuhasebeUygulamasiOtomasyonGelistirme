from datetime import date
from decimal import Decimal
from io import BytesIO

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.models.all_models import (
    ARAPMovement,
    Counterparty,
    Document,
    DocumentStatus,
    ExtractionRun,
    OCRRun,
    Payment,
    PaymentMethod,
    ReviewAction,
)
from app.schemas.document import DocumentExtractionSchema, LineItemSchema


def _upload_document(
    client: TestClient,
    auth_headers: dict[str, str],
    filename: str = "demo.jpg",
    content: bytes = b"dummy content",
    auto_process: bool = True,
):
    return client.post(
        f"/api/documents/upload?auto_process={'true' if auto_process else 'false'}",
        headers=auth_headers,
        files={"file": (filename, BytesIO(content), "image/jpeg")},
    )


def test_upload_document_processes_and_persists_related_records(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = _upload_document(client, auth_headers, filename="workflow_a.jpg")
    assert response.status_code == 201
    body = response.json()
    document_id = body["document_id"]
    assert body["job"]["status"] == "completed"

    detail_response = client.get(f"/api/documents/{document_id}", headers=auth_headers)
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["document_status"] == "approved"
    assert detail["ocr_text"]
    assert detail["currency"] == "TL"
    assert detail["extraction"]["currency"] == "TL"
    assert detail["counterparty_name"] == "ABC TEDARIK LTD"
    assert detail["review_tasks"] == []

    jobs_response = client.get(f"/api/jobs/{document_id}", headers=auth_headers)
    assert jobs_response.status_code == 200
    jobs = jobs_response.json()
    assert jobs["ocr_status"] == "completed"
    assert jobs["extraction_status"] == "completed"
    assert jobs["review_status"] is None

    list_response = client.get("/api/documents", headers=auth_headers)
    assert list_response.status_code == 200
    assert any(item["id"] == document_id for item in list_response.json())

    dashboard_response = client.get("/api/dashboard/summary", headers=auth_headers)
    assert dashboard_response.status_code == 200
    dashboard = dashboard_response.json()
    assert dashboard["uploaded_today_count"] >= 1
    assert any(item["id"] == document_id for item in dashboard["latest_documents"])

    counterparty_response = client.get(
        f"/api/counterparties/{detail['counterparty_id']}",
        headers=auth_headers,
    )
    assert counterparty_response.status_code == 200
    counterparty = counterparty_response.json()
    unpaid_sum = sum(
        Decimal(item["amount"])
        for item in counterparty["movements"]
        if item["payment_status"] == "unpaid"
    )
    assert Decimal(counterparty["open_balance"]) == unpaid_sum
    assert any(item["id"] == document_id for item in counterparty["recent_documents"])
    assert any(item["payment_status"] == "unpaid" for item in counterparty["movements"])

    with SessionLocal() as db:
        assert db.scalar(select(func.count(OCRRun.id)).where(OCRRun.document_id == document_id)) == 1
        assert (
            db.scalar(select(func.count(ExtractionRun.id)).where(ExtractionRun.document_id == document_id))
            == 1
        )
        assert (
            db.scalar(select(func.count(ARAPMovement.id)).where(ARAPMovement.source_document_id == document_id))
            == 1
        )


def test_upload_invalid_extension_returns_400(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.post(
        "/api/documents/upload?auto_process=true",
        headers=auth_headers,
        files={"file": ("demo.txt", BytesIO(b"text"), "text/plain")},
    )
    assert response.status_code == 400


def test_upload_without_scan_keeps_document_uploaded(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = _upload_document(client, auth_headers, filename="manual_scan.jpg", auto_process=False)
    assert response.status_code == 201
    body = response.json()
    assert body["job"]["status"] == "uploaded"

    detail_response = client.get(f"/api/documents/{body['document_id']}", headers=auth_headers)
    detail = detail_response.json()
    assert detail["document_status"] == "uploaded"
    assert detail["ocr_text"] is None


def test_scan_endpoint_processes_uploaded_document(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    upload_response = _upload_document(
        client,
        auth_headers,
        filename="scan_endpoint.jpg",
        auto_process=False,
    )
    document_id = upload_response.json()["document_id"]

    scan_response = client.post(f"/api/documents/{document_id}/scan", headers=auth_headers)
    assert scan_response.status_code == 200
    assert scan_response.json()["job"]["status"] == "completed"

    detail_response = client.get(f"/api/documents/{document_id}", headers=auth_headers)
    detail = detail_response.json()
    assert detail["document_status"] == "approved"
    assert detail["ocr_text"]


def test_reprocess_creates_additional_runs(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    upload_response = _upload_document(client, auth_headers, filename="workflow_reprocess.jpg")
    document_id = upload_response.json()["document_id"]

    response = client.post(f"/api/documents/{document_id}/reprocess", headers=auth_headers)
    assert response.status_code == 200

    with SessionLocal() as db:
        assert db.scalar(select(func.count(OCRRun.id)).where(OCRRun.document_id == document_id)) == 2
        assert (
            db.scalar(select(func.count(ExtractionRun.id)).where(ExtractionRun.document_id == document_id))
            == 2
        )


def test_low_confidence_document_goes_to_review_and_manual_approval_is_idempotent(
    client: TestClient, auth_headers: dict[str, str], monkeypatch
) -> None:
    class FakeOCRProvider:
        provider_name = "fake-ocr"

        def extract(self, file_path: str) -> dict:
            return {
                "plain_text": f"LOW CONF OCR {file_path}",
                "avg_confidence": Decimal("0.90"),
                "structured": {"source": "fake"},
            }

    class FakeLLMProvider:
        provider_name = "fake-llm"
        model_name = "fake-model"

        def extract(self, ocr_text: str):
            return (
                DocumentExtractionSchema(
                    document_type="invoice",
                    issue_date=date(2026, 3, 2),
                    document_number="INV-LOW-001",
                    seller_name="LOW CONF LTD",
                    seller_tax_id="9999999999",
                    currency="TRY",
                    subtotal=Decimal("100.00"),
                    vat_total=Decimal("20.00"),
                    grand_total=Decimal("120.00"),
                    line_items=[
                        LineItemSchema(description="Test satiri", line_total=Decimal("120.00"))
                    ],
                    confidence_score=Decimal("0.60"),
                    warnings=["confidence low"],
                ),
                {"source": "fake"},
            )

    monkeypatch.setattr("app.services.extraction.get_ocr_provider", lambda: FakeOCRProvider())
    monkeypatch.setattr("app.services.extraction.get_llm_provider", lambda: FakeLLMProvider())

    upload_response = _upload_document(client, auth_headers, filename="review_case.jpg")
    assert upload_response.status_code == 201
    document_id = upload_response.json()["document_id"]

    detail_response = client.get(f"/api/documents/{document_id}", headers=auth_headers)
    detail = detail_response.json()
    assert detail["document_status"] == "needs_review"
    assert detail["review_tasks"][-1]["reason_code"] == "low_confidence"

    with SessionLocal() as db:
        assert db.scalar(select(func.count(ARAPMovement.id)).where(ARAPMovement.source_document_id == document_id)) == 0

    approve_response = client.patch(
        f"/api/documents/{document_id}/review",
        headers=auth_headers,
        json={
            "action": "correct_and_approve",
            "document_number": "INV-LOW-001",
            "grand_total": "120.00",
            "notes": "manuel onay",
        },
    )
    assert approve_response.status_code == 200

    second_approve_response = client.patch(
        f"/api/documents/{document_id}/review",
        headers=auth_headers,
        json={
            "action": "approve",
            "notes": "tekrar onay",
        },
    )
    assert second_approve_response.status_code == 200

    with SessionLocal() as db:
        document = db.get(Document, document_id)
        assert document is not None
        assert db.scalar(select(func.count(ARAPMovement.id)).where(ARAPMovement.source_document_id == document_id)) == 1
        assert db.scalar(select(func.count(ReviewAction.id)).where(ReviewAction.review_task_id.is_not(None))) >= 1


def test_duplicate_document_detection_rejects_second_document(
    client: TestClient, auth_headers: dict[str, str], monkeypatch
) -> None:
    class FakeOCRProvider:
        provider_name = "duplicate-ocr"

        def extract(self, file_path: str) -> dict:
            return {
                "plain_text": f"DUP OCR {file_path}",
                "avg_confidence": Decimal("0.95"),
                "structured": {"source": "duplicate"},
            }

    class FakeLLMProvider:
        provider_name = "duplicate-llm"
        model_name = "duplicate-model"

        def extract(self, ocr_text: str):
            return (
                DocumentExtractionSchema(
                    document_type="invoice",
                    issue_date=date(2026, 3, 3),
                    document_number="INV-DUP-001",
                    seller_name="DUP TEDARIK",
                    seller_tax_id="5555555555",
                    currency="TRY",
                    subtotal=Decimal("100.00"),
                    vat_total=Decimal("20.00"),
                    grand_total=Decimal("120.00"),
                    line_items=[
                        LineItemSchema(description="Duplicate satir", line_total=Decimal("120.00"))
                    ],
                    confidence_score=Decimal("0.95"),
                    warnings=[],
                ),
                {"source": "duplicate"},
            )

    monkeypatch.setattr("app.services.extraction.get_ocr_provider", lambda: FakeOCRProvider())
    monkeypatch.setattr("app.services.extraction.get_llm_provider", lambda: FakeLLMProvider())

    first_response = _upload_document(client, auth_headers, filename="duplicate_1.jpg")
    second_response = _upload_document(client, auth_headers, filename="duplicate_2.jpg")
    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert "Bu belge daha once sisteme yuklendi" in second_response.json()["detail"]

    with SessionLocal() as db:
        rejected_status = db.scalar(select(DocumentStatus).where(DocumentStatus.code == "rejected"))
        second_document = db.scalar(select(Document).order_by(Document.id.desc()))
        assert rejected_status is not None
        assert second_document is not None
        assert second_document.document_status_id == rejected_status.id
        assert (
            db.scalar(
                select(func.count(Counterparty.id)).where(Counterparty.tax_id == "5555555555")
            )
            == 1
        )

    detail_response = client.get(f"/api/documents/{second_document.id}", headers=auth_headers)
    detail = detail_response.json()
    assert detail["document_status"] == "rejected"
    assert detail["fingerprint"] is None
    assert "Bu belge daha once sisteme yuklendi." in detail["warnings"]


def test_payment_creation_normalizes_method_alias(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    upload_response = _upload_document(client, auth_headers, filename="payment_source.jpg")
    detail = client.get(
        f"/api/documents/{upload_response.json()['document_id']}",
        headers=auth_headers,
    ).json()

    response = client.post(
        "/api/payments",
        headers=auth_headers,
        json={
            "counterparty_id": detail["counterparty_id"],
            "currency_code": "TRY",
            "payment_date": "2026-03-24",
            "amount": "500.00",
            "payment_method": "EFT",
            "reference_no": "PAY-001",
            "notes": "test payment",
        },
    )
    assert response.status_code == 201
    assert response.json()["payment_method"] == "bank_transfer"

    with SessionLocal() as db:
        payment = db.scalar(select(Payment).order_by(Payment.id.desc()))
        method = db.get(PaymentMethod, payment.payment_method_id) if payment else None
        assert payment is not None
        assert method is not None
        assert method.code == "bank_transfer"


def test_invalid_currency_returns_400_for_payment(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    upload_response = _upload_document(client, auth_headers, filename="payment_invalid_currency.jpg")
    detail = client.get(
        f"/api/documents/{upload_response.json()['document_id']}",
        headers=auth_headers,
    ).json()

    response = client.post(
        "/api/payments",
        headers=auth_headers,
        json={
            "counterparty_id": detail["counterparty_id"],
            "currency_code": "GBP",
            "payment_date": "2026-03-24",
            "amount": "500.00",
            "payment_method": "nakit",
        },
    )
    assert response.status_code == 400


def test_failed_processing_is_returned_and_logged(
    client: TestClient, auth_headers: dict[str, str], monkeypatch
) -> None:
    class FakeOCRProvider:
        provider_name = "failing-ocr"

        def extract(self, file_path: str) -> dict:
            return {
                "plain_text": f"FAIL OCR {file_path}",
                "avg_confidence": Decimal("0.95"),
                "structured": {"source": "failing"},
            }

    class FailingLLMProvider:
        provider_name = "failing-llm"
        model_name = "failing-model"

        def extract(self, ocr_text: str):
            raise RuntimeError("OpenAI LLM request failed with status 400: invalid schema")

    monkeypatch.setattr("app.services.extraction.get_ocr_provider", lambda: FakeOCRProvider())
    monkeypatch.setattr("app.services.extraction.get_llm_provider", lambda: FailingLLMProvider())

    response = _upload_document(client, auth_headers, filename="failing_case.jpg")
    assert response.status_code == 201
    body = response.json()
    assert body["job"]["status"] == "failed"
    assert "invalid schema" in body["job"]["error"]

    detail_response = client.get(f"/api/documents/{body['document_id']}", headers=auth_headers)
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["document_status"] == "failed"
    assert "invalid schema" in detail["latest_error"]
    assert any(item["action_code"] == "process_failed" for item in detail["audit_logs"])


def test_activity_logs_endpoint_lists_document_history(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    upload_response = _upload_document(client, auth_headers, filename="activity_case.jpg")
    document_id = upload_response.json()["document_id"]

    response = client.get(f"/api/activity/logs?document_id={document_id}", headers=auth_headers)
    assert response.status_code == 200
    items = response.json()
    assert items
    assert all(item["entity_name"] == "document" for item in items)
    assert any(item["action_code"] == "upload_document" for item in items)
