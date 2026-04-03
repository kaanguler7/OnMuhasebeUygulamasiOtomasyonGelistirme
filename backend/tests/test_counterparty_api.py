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

    second_response = client.post("/api/counterparties", headers=auth_headers, json=payload)
    assert second_response.status_code == 409
