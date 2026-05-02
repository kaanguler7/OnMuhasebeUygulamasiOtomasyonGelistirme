from decimal import Decimal

from fastapi.testclient import TestClient


def test_create_counterparty_and_reject_duplicate_tax_id(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    payload = {
        "legal_name": "Refactor Test Ltd",
        "tax_id": "8888888888",
        "counterparty_type_code": "vendor",
    }
    first_response = client.post("/api/counterparties", headers=auth_headers, json=payload)
    assert first_response.status_code == 201
    first_payload = first_response.json()
    assert first_payload["accounts"][0]["code"] == f"320.01.{first_payload['id']:06d}"

    second_response = client.post("/api/counterparties", headers=auth_headers, json=payload)
    assert second_response.status_code == 409


def test_list_counterparties_supports_search_and_limit(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    payloads = [
        {
            "legal_name": "Ajax Elektrik",
            "tax_id": "1111111111",
            "counterparty_type_code": "vendor",
        },
        {
            "legal_name": "Ajax Lojistik",
            "tax_id": "2222222222",
            "counterparty_type_code": "vendor",
        },
        {
            "legal_name": "Beta Ticaret",
            "tax_id": "3333333333",
            "counterparty_type_code": "vendor",
        },
    ]
    for payload in payloads:
        response = client.post("/api/counterparties", headers=auth_headers, json=payload)
        assert response.status_code == 201

    search_response = client.get("/api/counterparties?search=ajax&limit=1", headers=auth_headers)
    assert search_response.status_code == 200
    items = search_response.json()
    assert len(items) == 1
    assert "Ajax" in items[0]["legal_name"]
    assert items[0]["accounts"][0]["code"].startswith("320.01.")


def test_customer_counterparty_gets_120_muavin_account(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.post(
        "/api/counterparties",
        headers=auth_headers,
        json={
            "legal_name": "Muavin Musteri A.S.",
            "tax_id": "4444444444",
            "counterparty_type_code": "customer",
        },
    )
    assert response.status_code == 201
    payload = response.json()
    assert payload["counterparty_type"] == "customer"
    assert Decimal(str(payload["open_balance"])) == Decimal("0")
    assert payload["accounts"][0]["code"] == f"120.01.{payload['id']:06d}"

    detail_response = client.get(f"/api/counterparties/{payload['id']}", headers=auth_headers)
    assert detail_response.status_code == 200
    assert detail_response.json()["accounts"][0]["parent_code"] == "120"


def test_list_counterparties_supports_type_account_code_and_muavin_search(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    vendor_response = client.post(
        "/api/counterparties",
        headers=auth_headers,
        json={
            "legal_name": "Filtre Tedarik Muhasebe",
            "tax_id": "5555555551",
            "counterparty_type_code": "vendor",
        },
    )
    customer_response = client.post(
        "/api/counterparties",
        headers=auth_headers,
        json={
            "legal_name": "Filtre Musteri Muhasebe",
            "tax_id": "5555555552",
            "counterparty_type_code": "customer",
        },
    )
    assert vendor_response.status_code == 201
    assert customer_response.status_code == 201

    vendor = vendor_response.json()
    customer = customer_response.json()
    customer_code = customer["accounts"][0]["code"]

    type_response = client.get(
        "/api/counterparties?counterparty_type=customer&search=Filtre%20Musteri",
        headers=auth_headers,
    )
    assert type_response.status_code == 200
    type_items = type_response.json()
    assert any(item["id"] == customer["id"] for item in type_items)
    assert all(item["counterparty_type"] == "customer" for item in type_items)

    account_response = client.get(
        "/api/counterparties?account_code=320&search=Filtre%20Tedarik",
        headers=auth_headers,
    )
    assert account_response.status_code == 200
    account_items = account_response.json()
    assert any(item["id"] == vendor["id"] for item in account_items)
    assert all(any(account["code"].startswith("320") for account in item["accounts"]) for item in account_items)

    muavin_search_response = client.get(
        f"/api/counterparties?search={customer_code}",
        headers=auth_headers,
    )
    assert muavin_search_response.status_code == 200
    assert any(item["id"] == customer["id"] for item in muavin_search_response.json())
