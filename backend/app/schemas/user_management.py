from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class CompanyUserOut(BaseModel):
    user_id: int
    full_name: str
    email: EmailStr
    role_code: str
    role_name: str
    is_active: bool
    created_at: datetime


class CompanyUserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role_code: str = Field(pattern="^(admin|operator)$")


class CompanyUserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    password: str | None = Field(default=None, min_length=8, max_length=128)
    role_code: str | None = Field(default=None, pattern="^(admin|operator)$")
    is_active: bool | None = None
