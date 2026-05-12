import os
from pathlib import Path

from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.all_models import CompanyUser, Role, User
from app.services import settings_store


def _create_operator_and_headers(client):
    with SessionLocal() as db:
        operator_role = db.scalar(select(Role).where(Role.code == "operator"))
        admin_membership = db.scalar(select(CompanyUser).where(CompanyUser.user_id == 1))
        user = db.scalar(select(User).where(User.email == "operator@example.com"))
        if not user:
            user = User(
                full_name="Operator User",
                email="operator@example.com",
                password_hash=get_password_hash("Operator123!"),
                is_active=True,
            )
            db.add(user)
            db.flush()
        membership = db.scalar(
            select(CompanyUser).where(
                CompanyUser.company_id == admin_membership.company_id,
                CompanyUser.user_id == user.id,
            )
        )
        if not membership:
            db.add(
                CompanyUser(
                    company_id=admin_membership.company_id,
                    user_id=user.id,
                    role_id=operator_role.id,
                    is_active=True,
                )
            )
        db.commit()

    response = client.post(
        "/api/auth/login",
        json={"email": "operator@example.com", "password": "Operator123!"},
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_admin_can_create_list_and_update_company_user(client, auth_headers) -> None:
    create_response = client.post(
        "/api/users",
        headers=auth_headers,
        json={
            "full_name": "Test Operator",
            "email": "new.operator@example.com",
            "password": "StrongPass123!",
            "role_code": "operator",
        },
    )
    assert create_response.status_code == 201
    created = create_response.json()
    assert created["role_code"] == "operator"
    assert created["is_active"] is True

    list_response = client.get("/api/users", headers=auth_headers)
    assert list_response.status_code == 200
    assert any(item["email"] == "new.operator@example.com" for item in list_response.json())

    update_response = client.patch(
        f"/api/users/{created['user_id']}",
        headers=auth_headers,
        json={"role_code": "admin", "is_active": False},
    )
    assert update_response.status_code == 200
    updated = update_response.json()
    assert updated["role_code"] == "admin"
    assert updated["is_active"] is False


def test_admin_cannot_deactivate_or_demote_self(client, auth_headers) -> None:
    self_deactivate_response = client.patch(
        "/api/users/1",
        headers=auth_headers,
        json={"is_active": False},
    )
    assert self_deactivate_response.status_code == 400
    assert "pasife" in self_deactivate_response.json()["detail"]

    self_demote_response = client.patch(
        "/api/users/1",
        headers=auth_headers,
        json={"role_code": "operator"},
    )
    assert self_demote_response.status_code == 400
    assert "admin" in self_demote_response.json()["detail"]


def test_non_admin_user_cannot_access_admin_endpoints(client) -> None:
    operator_headers = _create_operator_and_headers(client)

    users_response = client.get("/api/users", headers=operator_headers)
    assert users_response.status_code == 403

    settings_response = client.get("/api/settings/system-config", headers=operator_headers)
    assert settings_response.status_code == 403

    activity_response = client.get("/api/activity/logs", headers=operator_headers)
    assert activity_response.status_code == 403


def test_system_and_integration_settings_routes_roundtrip(client, auth_headers, monkeypatch) -> None:
    env_path = Path("tests/.tmp_admin_settings.env")
    env_path.write_text("ONMUHASEBE_MAIL_PROVIDER=console\n", encoding="utf-8")
    monkeypatch.setattr(settings_store, "ENV_FILE_PATH", env_path)
    get_settings.cache_clear()

    tracked_keys = (
        "ONMUHASEBE_OCR_PROVIDER",
        "ONMUHASEBE_LLM_PROVIDER",
        "ONMUHASEBE_OPENAI_MODEL",
        "ONMUHASEBE_MISTRAL_MODEL",
        "ONMUHASEBE_OPENAI_API_KEY",
        "ONMUHASEBE_MISTRAL_API_KEY",
        "ONMUHASEBE_DEMO_ADMIN_EMAIL",
        "ONMUHASEBE_ACCOUNTING_PROVIDER",
        "ONMUHASEBE_ACCOUNTING_BASE_URL",
        "ONMUHASEBE_ACCOUNTING_API_KEY",
        "ONMUHASEBE_ACCOUNTING_USERNAME",
        "ONMUHASEBE_ACCOUNTING_PASSWORD",
        "ONMUHASEBE_ACCOUNTING_COMPANY_CODE",
        "ONMUHASEBE_ACCOUNTING_AUTO_EXPORT",
    )
    previous = {key: os.environ.get(key) for key in tracked_keys}

    try:
        system_response = client.put(
            "/api/settings/system-config",
            headers=auth_headers,
            json={
                "ocr_provider": "paddleocr",
                "llm_provider": "openai",
                "openai_model": "gpt-4o-mini",
                "mistral_model": "mistral-small-3.2",
                "openai_api_key": "openai-secret",
                "clear_openai_api_key": False,
                "mistral_api_key": "mistral-secret",
                "clear_mistral_api_key": False,
                "demo_admin_email": "ops@example.com",
            },
        )
        assert system_response.status_code == 200
        assert system_response.json()["ocr_provider"] == "paddleocr"
        assert system_response.json()["openai_api_key_set"] is True

        integration_response = client.put(
            "/api/settings/integration-config",
            headers=auth_headers,
            json={
                "accounting_provider": "logo",
                "accounting_base_url": "https://logo.example.com",
                "accounting_username": "robot",
                "accounting_company_code": "ACME",
                "accounting_auto_export": True,
                "accounting_api_key": "integration-key",
                "clear_accounting_api_key": False,
                "accounting_password": "integration-pass",
                "clear_accounting_password": False,
            },
        )
        assert integration_response.status_code == 200
        assert integration_response.json()["accounting_provider"] == "logo"
        assert integration_response.json()["accounting_api_key_set"] is True

        read_system_response = client.get("/api/settings/system-config", headers=auth_headers)
        assert read_system_response.status_code == 200
        assert read_system_response.json()["demo_admin_email"] == "ops@example.com"

        read_integration_response = client.get("/api/settings/integration-config", headers=auth_headers)
        assert read_integration_response.status_code == 200
        assert read_integration_response.json()["accounting_auto_export"] is True
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        get_settings.cache_clear()
        if env_path.exists():
            env_path.unlink()
