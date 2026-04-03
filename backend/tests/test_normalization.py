from app.models.document import ExtractionRun, OCRRun, ReviewAction, ReviewTask
from app.models.ledger import ARAPMovement, Payment
from app.models.notification import NotificationEvent


def test_lookup_fields_use_foreign_keys_instead_of_free_text() -> None:
    assert "status_id" in OCRRun.__table__.c
    assert "status" not in OCRRun.__table__.c

    assert "status_id" in ExtractionRun.__table__.c
    assert "status" not in ExtractionRun.__table__.c

    assert "status_id" in ReviewTask.__table__.c
    assert "reason_code_id" in ReviewTask.__table__.c
    assert "status" not in ReviewTask.__table__.c
    assert "reason_code" not in ReviewTask.__table__.c

    assert "action_type_id" in ReviewAction.__table__.c
    assert "action_type" not in ReviewAction.__table__.c

    assert "direction_id" in ARAPMovement.__table__.c
    assert "direction" not in ARAPMovement.__table__.c

    assert "payment_method_id" in Payment.__table__.c
    assert "payment_method" not in Payment.__table__.c

    assert "status_id" in NotificationEvent.__table__.c
    assert "status" not in NotificationEvent.__table__.c

