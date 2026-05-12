from datetime import UTC, date, datetime
from decimal import Decimal
from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models.all_models import (
    AccountingExportRun,
    AccountingEntry,
    AccountingEntryLine,
    ARAPMovement,
    AuditLog,
    ChartAccount,
    Company,
    Counterparty,
    CounterpartyType,
    Document,
    DocumentPage,
    DocumentStatus,
    ExtractionRun,
    MovementDirection,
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
    assert detail["accounting_entry"]["is_balanced"] is True
    assert {line["account_code"] for line in detail["accounting_entry"]["lines"]} == {
        "191",
        f"320.01.{detail['counterparty_id']:06d}",
        "770",
    }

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
    assert dashboard["period_label"]
    assert dashboard["uploaded_today_count"] >= 1
    assert dashboard["total_documents"] >= 1
    assert float(dashboard["total_expense"]) >= float(detail["grand_total"])
    assert len(dashboard["daily_totals"]) == 7
    assert any(item["code"] == "approved" for item in dashboard["status_breakdown"])
    assert any(item["legal_name"] == detail["counterparty_name"] for item in dashboard["top_counterparties"])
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
    assert any("320.01." in account_code for item in counterparty["recent_documents"] for account_code in item["account_codes"])
    assert any(item["payment_status"] == "unpaid" for item in counterparty["movements"])
    assert any(item["source_document_id"] == document_id for item in counterparty["movements"])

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
        assert (
            db.scalar(select(func.count(AccountingEntry.id)).where(AccountingEntry.document_id == document_id))
            == 1
        )


def test_chart_accounts_endpoint_and_document_account_code_filter(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = _upload_document(client, auth_headers, filename="account_filter.jpg")
    assert response.status_code == 201
    document_id = response.json()["document_id"]

    accounts_response = client.get("/api/accounting/accounts?search=770", headers=auth_headers)
    assert accounts_response.status_code == 200
    accounts = accounts_response.json()
    assert accounts[0]["code"] == "770"
    assert "Genel" in accounts[0]["name"]

    filtered_response = client.get("/api/documents?account_code=770", headers=auth_headers)
    assert filtered_response.status_code == 200
    filtered_items = filtered_response.json()
    assert any(item["id"] == document_id for item in filtered_items)
    assert all("770" in item["account_codes"] for item in filtered_items)

    parent_response = client.get("/api/documents?account_code=320", headers=auth_headers)
    assert parent_response.status_code == 200
    assert any(item["id"] == document_id for item in parent_response.json())

    detail = client.get(f"/api/documents/{document_id}", headers=auth_headers).json()
    subaccount_code = next(
        line["account_code"]
        for line in detail["accounting_entry"]["lines"]
        if line["account_code"].startswith("320.")
    )
    subaccount_response = client.get(
        f"/api/documents?account_code={subaccount_code}",
        headers=auth_headers,
    )
    assert subaccount_response.status_code == 200
    assert any(item["id"] == document_id for item in subaccount_response.json())

    missing_response = client.get("/api/documents?account_code=600", headers=auth_headers)
    assert missing_response.status_code == 200
    assert all(item["id"] != document_id for item in missing_response.json())

    with SessionLocal() as db:
        entry = db.scalar(select(AccountingEntry).where(AccountingEntry.document_id == document_id))
        account_codes = {
            db.get(ChartAccount, line.account_id).code
            for line in db.scalars(select(AccountingEntryLine).where(AccountingEntryLine.entry_id == entry.id))
        }
        assert account_codes == {"191", subaccount_code, "770"}


def test_income_document_creates_customer_credit_movement_and_dashboard_income(
    client: TestClient, auth_headers: dict[str, str], monkeypatch
) -> None:
    class FakeOCRProvider:
        provider_name = "income-ocr"

        def extract(self, file_path: str) -> dict:
            return {
                "plain_text": f"INCOME OCR {file_path}",
                "avg_confidence": Decimal("0.94"),
                "structured": {"source": "income"},
            }

    class FakeLLMProvider:
        provider_name = "income-llm"
        model_name = "income-model"

        def extract(self, ocr_text: str):
            return (
                DocumentExtractionSchema(
                    document_type="invoice",
                    business_flow="income",
                    issue_date=date(2026, 3, 5),
                    document_number="SAT-2026-001",
                    seller_name="DEMO SIRKET A.S.",
                    seller_tax_id="1111111111",
                    counterparty_name="OMEGA TICARET A.S.",
                    counterparty_tax_id="7777777777",
                    currency="TRY",
                    subtotal=Decimal("1000.00"),
                    vat_total=Decimal("200.00"),
                    grand_total=Decimal("1200.00"),
                    line_items=[
                        LineItemSchema(description="Danismanlik", line_total=Decimal("1000.00"))
                    ],
                    confidence_score=Decimal("0.95"),
                    warnings=[],
                ),
                {"source": "income"},
            )

    monkeypatch.setattr("app.services.extraction.get_ocr_provider", lambda: FakeOCRProvider())
    monkeypatch.setattr("app.services.extraction.get_llm_provider", lambda: FakeLLMProvider())

    response = _upload_document(client, auth_headers, filename="income_case.jpg")
    assert response.status_code == 201
    document_id = response.json()["document_id"]

    detail = client.get(f"/api/documents/{document_id}", headers=auth_headers).json()
    assert detail["document_status"] == "approved"
    assert detail["counterparty_name"] == "OMEGA TICARET A.S."
    assert detail["extraction"]["business_flow"] == "income"
    assert {line["account_code"] for line in detail["accounting_entry"]["lines"]} == {
        f"120.01.{detail['counterparty_id']:06d}",
        "391",
        "600",
    }

    dashboard = client.get("/api/dashboard/summary", headers=auth_headers).json()
    assert float(dashboard["total_income"]) >= 1200.0

    with SessionLocal() as db:
        counterparty = db.get(Counterparty, detail["counterparty_id"])
        movement = db.scalar(select(ARAPMovement).where(ARAPMovement.source_document_id == document_id))
        counterparty_type = db.get(CounterpartyType, counterparty.counterparty_type_id) if counterparty else None
        direction = db.get(MovementDirection, movement.direction_id) if movement else None
        assert counterparty is not None
        assert counterparty_type is not None
        assert counterparty_type.code == "customer"
        assert movement is not None
        assert direction is not None
        assert direction.code == "credit"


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


def test_list_documents_supports_status_type_and_search_filters(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    approved_response = _upload_document(client, auth_headers, filename="filter_approved.jpg")
    uploaded_response = _upload_document(
        client,
        auth_headers,
        filename="filter_uploaded.jpg",
        auto_process=False,
    )
    approved_document_id = approved_response.json()["document_id"]
    uploaded_document_id = uploaded_response.json()["document_id"]

    response = client.get(
        "/api/documents?document_status=approved&document_type=receipt&search=abc%20tedarik",
        headers=auth_headers,
    )
    assert response.status_code == 200
    items = response.json()
    assert any(item["id"] == approved_document_id for item in items)
    assert all(item["document_status"] == "approved" for item in items)
    assert all(item["document_type"] == "receipt" for item in items)
    assert all((item["counterparty_name"] or "").lower().find("abc") >= 0 for item in items)
    assert all(item["id"] != uploaded_document_id for item in items)

    limited_response = client.get("/api/documents?limit=1", headers=auth_headers)
    assert limited_response.status_code == 200
    assert len(limited_response.json()) == 1


def test_document_file_endpoint_returns_uploaded_file(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    payload = b"preview-bytes"
    response = _upload_document(
        client,
        auth_headers,
        filename="preview_case.jpg",
        content=payload,
        auto_process=False,
    )
    document_id = response.json()["document_id"]

    detail_response = client.get(f"/api/documents/{document_id}", headers=auth_headers)
    file_id = detail_response.json()["files"][0]["id"]

    file_response = client.get(
        f"/api/documents/{document_id}/files/{file_id}?disposition=inline",
        headers=auth_headers,
    )
    assert file_response.status_code == 200
    assert file_response.content == payload
    assert "image/jpeg" in file_response.headers["content-type"]
    assert "inline" in file_response.headers["content-disposition"]


def test_document_preview_endpoint_prefers_preprocessed_file(
    client: TestClient, auth_headers: dict[str, str], monkeypatch
) -> None:
    preview_bytes = b"\x89PNG\r\n\x1a\npreview"

    def fake_prepare(storage_path: str, document_id: int) -> dict:
        preview_path = Path(get_settings().upload_root) / f"prepared_{document_id}.png"
        preview_path.write_bytes(preview_bytes)
        return {
            "ocr_input_path": storage_path,
            "preview_image_path": str(preview_path),
            "width": 160,
            "height": 80,
            "metadata": {"status": "prepared"},
        }

    monkeypatch.setattr("app.services.extraction.prepare_document_for_ocr", fake_prepare)

    response = _upload_document(client, auth_headers, filename="preview_pipeline.jpg")
    document_id = response.json()["document_id"]

    preview_response = client.get(f"/api/documents/{document_id}/preview", headers=auth_headers)
    assert preview_response.status_code == 200
    assert preview_response.content == preview_bytes
    assert "image/png" in preview_response.headers["content-type"]

    with SessionLocal() as db:
        page = db.scalar(select(DocumentPage).where(DocumentPage.document_id == document_id))
        assert page is not None
        assert page.preview_image_path is not None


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
            "issue_date": "",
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


def test_manual_approval_keeps_income_direction_for_reviewed_sales_document(
    client: TestClient, auth_headers: dict[str, str], monkeypatch
) -> None:
    class FakeOCRProvider:
        provider_name = "income-review-ocr"

        def extract(self, file_path: str) -> dict:
            return {
                "plain_text": f"INCOME REVIEW OCR {file_path}",
                "avg_confidence": Decimal("0.91"),
                "structured": {"source": "income-review"},
            }

    class FakeLLMProvider:
        provider_name = "income-review-llm"
        model_name = "income-review-model"

        def extract(self, ocr_text: str):
            return (
                DocumentExtractionSchema(
                    document_type="invoice",
                    business_flow="income",
                    issue_date=date(2026, 3, 6),
                    document_number="SAT-REVIEW-001",
                    seller_name="DEMO SIRKET A.S.",
                    seller_tax_id="1111111111",
                    counterparty_name="BETA MAGAZACILIK A.S.",
                    counterparty_tax_id="8888888888",
                    currency="TRY",
                    subtotal=Decimal("1000.00"),
                    vat_total=Decimal("200.00"),
                    grand_total=Decimal("1200.00"),
                    line_items=[
                        LineItemSchema(description="Aylik hizmet", line_total=Decimal("1000.00"))
                    ],
                    confidence_score=Decimal("0.55"),
                    warnings=["confidence low"],
                ),
                {"source": "income-review"},
            )

    monkeypatch.setattr("app.services.extraction.get_ocr_provider", lambda: FakeOCRProvider())
    monkeypatch.setattr("app.services.extraction.get_llm_provider", lambda: FakeLLMProvider())

    upload_response = _upload_document(client, auth_headers, filename="income_review_case.jpg")
    assert upload_response.status_code == 201
    document_id = upload_response.json()["document_id"]

    detail_response = client.get(f"/api/documents/{document_id}", headers=auth_headers)
    detail = detail_response.json()
    assert detail["document_status"] == "needs_review"
    assert detail["extraction"]["business_flow"] == "income"

    approve_response = client.patch(
        f"/api/documents/{document_id}/review",
        headers=auth_headers,
        json={
            "action": "correct_and_approve",
            "document_number": "SAT-REVIEW-001",
            "grand_total": "1200.00",
        },
    )
    assert approve_response.status_code == 200

    with SessionLocal() as db:
        movement = db.scalar(select(ARAPMovement).where(ARAPMovement.source_document_id == document_id))
        direction = db.get(MovementDirection, movement.direction_id) if movement else None
        assert movement is not None
        assert direction is not None
        assert direction.code == "credit"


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
    assert "Bu belge daha önce sisteme yüklendi" in second_response.json()["detail"]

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
    assert "Bu belge daha önce sisteme yüklendi." in detail["warnings"]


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


def test_reprocess_success_clears_stale_last_error(
    client: TestClient, auth_headers: dict[str, str], monkeypatch
) -> None:
    class FakeOCRProvider:
        provider_name = "recovery-ocr"

        def extract(self, file_path: str) -> dict:
            return {
                "plain_text": f"RECOVERY OCR {file_path}",
                "avg_confidence": Decimal("0.95"),
                "structured": {"source": "recovery"},
            }

    class RecoveringLLMProvider:
        provider_name = "recovery-llm"
        model_name = "recovery-model"
        calls = 0

        def extract(self, ocr_text: str):
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("invalid schema")
            return (
                DocumentExtractionSchema(
                    document_type="invoice",
                    business_flow="expense",
                    issue_date=date(2026, 3, 7),
                    document_number="REC-001",
                    seller_name="Recovery Supplier",
                    counterparty_name="Recovery Supplier",
                    currency="TRY",
                    subtotal=Decimal("100.00"),
                    vat_total=Decimal("20.00"),
                    grand_total=Decimal("120.00"),
                    confidence_score=Decimal("0.95"),
                    warnings=[],
                ),
                {"source": "recovery"},
            )

    recovering_provider = RecoveringLLMProvider()
    monkeypatch.setattr("app.services.extraction.get_ocr_provider", lambda: FakeOCRProvider())
    monkeypatch.setattr("app.services.extraction.get_llm_provider", lambda: recovering_provider)

    response = _upload_document(client, auth_headers, filename="recovery_case.jpg")
    document_id = response.json()["document_id"]
    assert response.json()["job"]["status"] == "failed"

    response = client.post(f"/api/documents/{document_id}/reprocess", headers=auth_headers)
    assert response.status_code == 200

    detail = client.get(f"/api/documents/{document_id}", headers=auth_headers).json()
    job = client.get(f"/api/jobs/{document_id}", headers=auth_headers).json()

    assert detail["document_status"] == "approved"
    assert detail["latest_error"] is None
    assert job["last_error"] is None


def test_auto_export_creates_accounting_export_run_for_approved_document(
    client: TestClient, auth_headers: dict[str, str], monkeypatch
) -> None:
    monkeypatch.setenv("ONMUHASEBE_ACCOUNTING_PROVIDER", "logo")
    monkeypatch.setenv("ONMUHASEBE_ACCOUNTING_AUTO_EXPORT", "true")
    monkeypatch.setenv("ONMUHASEBE_ACCOUNTING_COMPANY_CODE", "DEMO")
    get_settings.cache_clear()

    try:
        response = _upload_document(client, auth_headers, filename="auto_export.jpg")
        assert response.status_code == 201
        document_id = response.json()["document_id"]

        detail_response = client.get(f"/api/documents/{document_id}", headers=auth_headers)
        assert detail_response.status_code == 200
        detail = detail_response.json()
        assert detail["exports"]
        assert detail["exports"][0]["provider_name"] == "logo"
        assert detail["exports"][0]["status"] == "prepared"

        with SessionLocal() as db:
            assert (
                db.scalar(
                    select(func.count(AccountingExportRun.id)).where(AccountingExportRun.document_id == document_id)
                )
                == 1
            )
    finally:
        get_settings.cache_clear()


def test_manual_export_endpoint_creates_export_run_for_approved_document(
    client: TestClient, auth_headers: dict[str, str], monkeypatch
) -> None:
    monkeypatch.setenv("ONMUHASEBE_ACCOUNTING_PROVIDER", "parasut")
    monkeypatch.setenv("ONMUHASEBE_ACCOUNTING_AUTO_EXPORT", "false")
    get_settings.cache_clear()

    try:
        response = _upload_document(client, auth_headers, filename="manual_export.jpg")
        assert response.status_code == 201
        document_id = response.json()["document_id"]

        export_response = client.post(f"/api/documents/{document_id}/export", headers=auth_headers)
        assert export_response.status_code == 200
        export_payload = export_response.json()
        assert export_payload["provider_name"] == "parasut"
        assert export_payload["status"] == "prepared"

        detail_response = client.get(f"/api/documents/{document_id}", headers=auth_headers)
        detail = detail_response.json()
        assert len(detail["exports"]) == 1
    finally:
        get_settings.cache_clear()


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


def test_activity_logs_endpoint_excludes_other_company_entries(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    _upload_document(client, auth_headers, filename="activity_scope_case.jpg")

    with SessionLocal() as db:
        other_company = Company(name="Diğer Şirket", tax_id="5555555555", email="other@example.com")
        db.add(other_company)
        db.flush()
        db.add(
            AuditLog(
                company_id=other_company.id,
                user_id=None,
                entity_name="document",
                entity_id=999999,
                action_code="foreign_company_log",
                before_json=None,
                after_json=None,
                created_at=datetime.now(UTC),
            )
        )
        db.commit()

    response = client.get("/api/activity/logs", headers=auth_headers)
    assert response.status_code == 200
    items = response.json()
    assert items
    assert all(item["action_code"] != "foreign_company_log" for item in items)
