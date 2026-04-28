from __future__ import annotations
import datetime as dt
from pydantic import BaseModel, Field

class ItemOut(BaseModel):
    id: str
    title: str
    date: dt.datetime
    level: str
    state: str | None = None
    publisher: str
    docType: str = Field(alias="doc_type")
    topics: list[str]
    summary: str
    url: str

    class Config:
        populate_by_name = True

class ChatRequest(BaseModel):
    message: str
    context: dict = {}

class SourceOut(BaseModel):
    id: str
    name: str
    level: str
    state: str | None = None
    type: str
    url: str
    enabled: bool
    tags: list[str] = []
    polling_minutes: int
    last_fetch_at: dt.datetime | None = None
    last_fetch_status: str = "never"
    last_error: str = ""

class SourceIn(BaseModel):
    id: str
    name: str
    level: str
    state: str | None = None
    type: str
    url: str
    enabled: bool = True
    tags: list[str] = []
    polling_minutes: int = 60
    params: dict = {}
    items_path: str = ""
    mapping: dict = {}

class AlertOut(BaseModel):
    id: int
    name: str
    query: str
    level: str
    state: str
    topic: str
    enabled: bool
    email_to: list[str] = []
    webhook_url: str = ""
    last_run_at: dt.datetime | None = None

class AlertIn(BaseModel):
    name: str
    query: str = ""
    level: str = "Alle"
    state: str = ""
    topic: str = ""
    enabled: bool = True
    email_to: list[str] = []
    webhook_url: str = ""
