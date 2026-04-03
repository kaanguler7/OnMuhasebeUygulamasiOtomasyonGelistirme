from celery import Celery

from app.core.config import get_settings


settings = get_settings()
celery_app = Celery("onmuhasebe")
celery_app.conf.broker_url = "redis://localhost:6379/0"
celery_app.conf.result_backend = "redis://localhost:6379/1"

