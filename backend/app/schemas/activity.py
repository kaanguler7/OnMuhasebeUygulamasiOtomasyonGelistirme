from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ActivityLogOut(BaseModel):
    id: int
    user_id: int | None = None
    user_email: str | None = None
    user_name: str | None = None
    entity_name: str
    entity_id: int
    action_code: str
    before: Any = None
    after: Any = None
    created_at: datetime


class NotificationEventOut(BaseModel):
    id: int
    notification_type: str
    recipient_email: str
    status: str
    sent_at: datetime | None = None
    error_message: str | None = None


class ActivityLogFilterOut(BaseModel):
    items: list[ActivityLogOut] = Field(default_factory=list)
