from __future__ import annotations

import datetime as dt
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String, Text, DateTime, Boolean, Integer

class Base(DeclarativeBase):
    pass

class Source(Base):
    __tablename__ = "sources"

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    level: Mapped[str] = mapped_column(String(20))  # Bund | Land
    state: Mapped[str | None] = mapped_column(String(20), nullable=True)
    type: Mapped[str] = mapped_column(String(30))   # rss | json | html_watch
    url: Mapped[str] = mapped_column(Text)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    tags: Mapped[str] = mapped_column(Text, default="")   # comma-separated
    polling_minutes: Mapped[int] = mapped_column(Integer, default=60)
    # JSON specific
    params_json: Mapped[str] = mapped_column(Text, default="{}")
    items_path: Mapped[str] = mapped_column(String(255), default="")
    mapping_json: Mapped[str] = mapped_column(Text, default="{}")

    last_fetch_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_fetch_status: Mapped[str] = mapped_column(String(30), default="never")  # ok | error | never
    last_error: Mapped[str] = mapped_column(Text, default="")

    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=lambda: dt.datetime.now(dt.timezone.utc))

class Item(Base):
    __tablename__ = "items"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)  # deterministic hash or remote id
    source_id: Mapped[str] = mapped_column(String(80))
    title: Mapped[str] = mapped_column(Text)
    date: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True))
    publisher: Mapped[str] = mapped_column(String(255), default="")
    level: Mapped[str] = mapped_column(String(20), default="")  # Bund | Land
    state: Mapped[str | None] = mapped_column(String(20), nullable=True)
    doc_type: Mapped[str] = mapped_column(String(80), default="")
    topics: Mapped[str] = mapped_column(Text, default="")  # comma-separated
    summary: Mapped[str] = mapped_column(Text, default="")
    url: Mapped[str] = mapped_column(Text)
    canonical_url: Mapped[str] = mapped_column(Text, default="")
    text: Mapped[str] = mapped_column(Text, default="")
    raw_json: Mapped[str] = mapped_column(Text, default="{}")

    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=lambda: dt.datetime.now(dt.timezone.utc))

class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120))
    query: Mapped[str] = mapped_column(Text, default="")  # FTS query
    level: Mapped[str] = mapped_column(String(20), default="Alle")  # Alle | Bund | Land
    state: Mapped[str] = mapped_column(String(20), default="")
    topic: Mapped[str] = mapped_column(String(80), default="")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    # delivery
    email_to: Mapped[str] = mapped_column(Text, default="")      # comma-separated
    webhook_url: Mapped[str] = mapped_column(Text, default="")   # optional

    last_run_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=lambda: dt.datetime.now(dt.timezone.utc))

class AlertHit(Base):
    __tablename__ = "alert_hits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    alert_id: Mapped[int] = mapped_column(Integer)
    item_id: Mapped[str] = mapped_column(String(100))
    hit_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=lambda: dt.datetime.now(dt.timezone.utc))
