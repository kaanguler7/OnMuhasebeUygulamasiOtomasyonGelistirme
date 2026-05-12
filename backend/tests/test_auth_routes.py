from datetime import timedelta

from fastapi.testclient import TestClient

from app.core.security import create_token


def test_refresh_token_and_me_endpoint(
    client: TestClient, auth_headers: dict[str, str], refresh_token: str
) -> None:
    me_response = client.get("/api/auth/me", headers=auth_headers)
    assert me_response.status_code == 200
    assert me_response.json()["email"] == "admin@example.com"
    assert me_response.json()["role_code"] == "admin"

    refresh_response = client.post(
        "/api/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_response.status_code == 200
    assert refresh_response.json()["access_token"]
    assert refresh_response.json()["refresh_token"]


def test_refresh_rejects_access_token(
    client: TestClient, auth_token: str
) -> None:
    response = client.post(
        "/api/auth/refresh",
        json={"refresh_token": auth_token},
    )
    assert response.status_code == 401


def test_expired_access_token_returns_401(client: TestClient) -> None:
    expired_access_token = create_token(
        "admin@example.com",
        expires_delta=timedelta(minutes=-1),
        token_type="access",
    )

    response = client.get(
        "/api/documents",
        headers={"Authorization": f"Bearer {expired_access_token}"},
    )

    assert response.status_code == 401
    assert "Oturum süresi doldu" in response.json()["detail"]


def test_expired_refresh_token_returns_401(client: TestClient) -> None:
    expired_refresh_token = create_token(
        "admin@example.com",
        expires_delta=timedelta(minutes=-1),
        token_type="refresh",
    )

    response = client.post(
        "/api/auth/refresh",
        json={"refresh_token": expired_refresh_token},
    )

    assert response.status_code == 401
    assert "Yenileme oturumu süresi doldu" in response.json()["detail"]
