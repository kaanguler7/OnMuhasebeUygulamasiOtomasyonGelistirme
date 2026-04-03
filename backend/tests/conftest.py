# ruff: noqa: E402

import os
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


TEST_DB_PATH = Path("test.db")
TEST_UPLOAD_ROOT = Path("tests/.storage")

os.environ.setdefault("ONMUHASEBE_DATABASE_URL", "sqlite:///./test.db")
os.environ.setdefault("ONMUHASEBE_TASK_MODE", "inline")
os.environ.setdefault("ONMUHASEBE_OCR_PROVIDER", "mock")
os.environ.setdefault("ONMUHASEBE_LLM_PROVIDER", "heuristic")
os.environ.setdefault("ONMUHASEBE_UPLOAD_ROOT", str(TEST_UPLOAD_ROOT))
os.environ.setdefault("ONMUHASEBE_MAIL_PROVIDER", "console")

if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()
if TEST_UPLOAD_ROOT.exists():
    shutil.rmtree(TEST_UPLOAD_ROOT)

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.main import app
from app.seed import init_db


@pytest.fixture(scope="session", autouse=True)
def initialize_test_environment():
    get_settings.cache_clear()
    init_db()
    yield
    get_settings.cache_clear()
    if TEST_UPLOAD_ROOT.exists():
        shutil.rmtree(TEST_UPLOAD_ROOT)


@pytest.fixture()
def client(initialize_test_environment):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def auth_token(client: TestClient) -> str:
    response = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "Admin123!"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture()
def refresh_token(client: TestClient) -> str:
    response = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "Admin123!"},
    )
    assert response.status_code == 200
    return response.json()["refresh_token"]


@pytest.fixture()
def auth_headers(auth_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {auth_token}"}


@pytest.fixture()
def db_session():
    with SessionLocal() as db:
        yield db
