from sqlalchemy import select
from sqlalchemy.orm import Session


def get_reference(db: Session, model, code: str):
    row = db.scalar(select(model).where(model.code == code))
    if not row:
        raise ValueError(f"Reference code not found: {model.__name__}.{code}")
    return row


def get_reference_id(db: Session, model, code: str) -> int:
    return get_reference(db, model, code).id


def build_code_map(db: Session, model) -> dict[int, str]:
    return {item.id: item.code for item in db.scalars(select(model)).all()}

