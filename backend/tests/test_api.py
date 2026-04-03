from io import BytesIO

from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_login_and_list_documents(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/documents", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_upload_document_creates_record(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    payload = BytesIO(b"dummy content")
    response = client.post(
        "/api/documents/upload",
        headers=auth_headers,
        files={"file": ("demo.jpg", payload, "image/jpeg")},
    )
    assert response.status_code == 201
    body = response.json()
    assert "document_id" in body
