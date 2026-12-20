from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class NewApplication(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    company: str = Field(min_length=1, max_length=200)
    inn: str = Field(pattern=r"^[0-9]{10}$")
    director: str = Field(min_length=1, max_length=150)
    address: str = Field(min_length=1, max_length=300)
    currency: Literal["RUB", "CNY"]
    documents_complete: bool


class ApplicationView(NewApplication):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    number: str
    status: str
    created_at: datetime
    updated_at: datetime
    compliance_ok: bool | None
    details_ok: bool | None
    account_number: str | None


class Page(BaseModel):
    items: list[ApplicationView]
    total: int


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    comment: str = Field(default="", max_length=500)
    passed: bool | None = None
    documents_complete: bool | None = None
    account_number: str | None = Field(default=None, pattern=r"^[0-9]{20}$")


class Event(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    application_id: UUID
    action: str
    from_status: str | None
    to_status: str
    actor_role: str
    actor: str
    comment: str
    occurred_at: datetime


class Health(BaseModel):
    status: str
    db: str


class Error(BaseModel):
    error: str
    detail: str
