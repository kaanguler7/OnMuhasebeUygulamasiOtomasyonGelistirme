from app.core.config import get_settings
from app.core.database import SessionLocal
from app.services.extraction import process_document
from app.tasks.worker import celery_app


@celery_app.task(name="process_document_task")
def process_document_task(document_id: int) -> dict:
    with SessionLocal() as db:
        return process_document(db, document_id)


def dispatch_document_processing(document_id: int) -> dict | None:
    settings = get_settings()
    if settings.task_mode == "celery":
        process_document_task.delay(document_id)
        return None

    with SessionLocal() as db:
        return process_document(db, document_id)

