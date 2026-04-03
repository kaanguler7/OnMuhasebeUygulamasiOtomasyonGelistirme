from sqlalchemy import UniqueConstraint, select

from app.core.database import SessionLocal
from app.models.all_models import (
    CompanyUser,
    Document,
    DocumentLineItem,
    DocumentPage,
    JobStatus,
    NotificationStatus,
    OCRPageResult,
    PaymentAllocation,
    PaymentMethod,
    ReviewActionType,
    ReviewReasonCode,
    ReviewStatus,
)


def _unique_sets(model) -> set[tuple[str, ...]]:
    return {
        tuple(column.name for column in constraint.columns)
        for constraint in model.__table__.constraints
        if isinstance(constraint, UniqueConstraint)
    }


def test_core_unique_constraints_match_3nf_plan() -> None:
    assert ("company_id", "user_id") in _unique_sets(CompanyUser)
    assert ("company_id", "fingerprint") in _unique_sets(Document)
    assert ("document_id", "page_no") in _unique_sets(DocumentPage)
    assert ("document_id", "line_no") in _unique_sets(DocumentLineItem)
    assert ("ocr_run_id", "document_page_id") in _unique_sets(OCRPageResult)
    assert ("payment_id", "ar_ap_movement_id") in _unique_sets(PaymentAllocation)


def test_normalized_lookup_tables_are_seeded() -> None:
    with SessionLocal() as db:
        assert db.scalar(select(JobStatus).where(JobStatus.code == "processing")) is not None
        assert db.scalar(select(ReviewStatus).where(ReviewStatus.code == "open")) is not None
        assert (
            db.scalar(
                select(ReviewReasonCode).where(ReviewReasonCode.code == "duplicate_document")
            )
            is not None
        )
        assert (
            db.scalar(
                select(ReviewActionType).where(ReviewActionType.code == "correct_and_approve")
            )
            is not None
        )
        assert db.scalar(select(PaymentMethod).where(PaymentMethod.code == "bank_transfer")) is not None
        assert db.scalar(select(NotificationStatus).where(NotificationStatus.code == "sent")) is not None
