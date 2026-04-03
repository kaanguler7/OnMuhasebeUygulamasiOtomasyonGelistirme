from datetime import datetime

from pydantic import BaseModel


class MessageResponse(BaseModel):
    message: str


class OptionItem(BaseModel):
    code: str
    name: str


class AuditLogOut(BaseModel):
    id: int
    entity_name: str
    action_code: str
    created_at: datetime

    model_config = {"from_attributes": True}

