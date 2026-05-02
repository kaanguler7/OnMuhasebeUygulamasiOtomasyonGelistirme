from fastapi.testclient import TestClient


def test_account_plan_summary_defaults_to_month_window_and_groups_income_expense(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    upload_response = client.post(
        "/api/documents/upload?auto_process=true",
        headers=auth_headers,
        files={"file": ("account_plan_summary.jpg", b"dummy content", "image/jpeg")},
    )
    assert upload_response.status_code == 201

    default_response = client.get("/api/accounting/account-plan-summary", headers=auth_headers)
    assert default_response.status_code == 200
    default_payload = default_response.json()
    assert default_payload["start_date"]
    assert default_payload["end_date"]
    assert default_payload["date_basis"] == "uploaded"
    assert default_payload["period_label"]
    assert default_payload["account_count"] >= default_payload["active_account_count"] >= 1

    response = client.get(
        "/api/accounting/account-plan-summary?start_date=2026-01-01&end_date=2026-12-31&date_basis=document",
        headers=auth_headers,
    )
    assert response.status_code == 200
    payload = response.json()

    assert payload["date_basis"] == "document"
    assert payload["account_count"] >= payload["active_account_count"] >= 1
    assert float(payload["total_expense"]) >= 0
    assert "items" in payload

    account_770 = next(item for item in payload["items"] if item["code"] == "770")
    assert "gider" in account_770["meaning"].lower()
    assert float(account_770["expense_total"]) > 0
    assert account_770["document_count"] >= 1

    account_320 = next(item for item in payload["items"] if item["code"].startswith("320.01."))
    assert "Tedarik" in account_320["meaning"] or "tedarik" in account_320["meaning"].lower()
    assert float(account_320["total_credit"]) > 0


def test_account_plan_summary_respects_explicit_date_range(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.get(
        "/api/accounting/account-plan-summary?start_date=2000-01-01&end_date=2000-01-31",
        headers=auth_headers,
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["start_date"] == "2000-01-01"
    assert payload["end_date"] == "2000-01-31"
    assert payload["date_basis"] == "uploaded"
    assert float(payload["total_income"]) == 0
    assert float(payload["total_expense"]) == 0
    assert all(item["document_count"] == 0 for item in payload["items"])
