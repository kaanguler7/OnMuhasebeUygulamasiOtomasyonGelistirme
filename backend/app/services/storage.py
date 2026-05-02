from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.core.config import get_settings


ALLOWED_SUFFIXES = {".pdf", ".png", ".jpg", ".jpeg"}


def ensure_storage() -> Path:
    settings = get_settings()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    return settings.upload_path


def resolve_storage_path(storage_path: str) -> Path:
    root = ensure_storage().resolve()
    resolved = Path(storage_path).resolve()
    if resolved != root and root not in resolved.parents:
        raise ValueError("Geçersiz dosya yolu")
    if not resolved.exists():
        raise FileNotFoundError("Dosya bulunamadı")
    return resolved


async def save_upload(file: UploadFile) -> dict:
    root = ensure_storage()
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise ValueError("Desteklenmeyen dosya türü")

    content = await file.read()
    digest = sha256(content).hexdigest()
    safe_name = f"{uuid4().hex}{suffix}"
    target = root / safe_name
    target.write_bytes(content)

    return {
        "storage_path": str(target),
        "original_filename": file.filename or safe_name,
        "mime_type": file.content_type or "application/octet-stream",
        "file_size": len(content),
        "sha256_hash": digest,
        "suffix": suffix,
        "content": content,
    }
