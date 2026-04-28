from __future__ import annotations

import json
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select

from .config import settings
from .db import get_db
from .models import Item, Source, Alert
from .schemas import ItemOut, ChatRequest, SourceOut, SourceIn, AlertOut, AlertIn
from .utils import split_csv, join_csv
from .rag.retriever import search_items
from .rag.chat import answer as chat_answer
from .ingest.topics import load_topics

app = FastAPI(title=settings.APP_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/items", response_model=list[ItemOut])
def get_items(
    query: str = "",
    level: str = "Alle",
    state: str = "",
    topic: str = "",
    limit: int = 50,
    db: Session = Depends(get_db),
):
    items = search_items(db, query=query, level=level, state=state, topic=topic, limit=min(limit, 200))
    out = []
    for it in items:
        out.append(ItemOut(
            id=it.id,
            title=it.title,
            date=it.date,
            level=it.level,
            state=it.state,
            publisher=it.publisher,
            doc_type=it.doc_type,
            topics=split_csv(it.topics),
            summary=it.summary,
            url=it.url,
        ))
    return out

@app.post("/api/chat")
def chat(req: ChatRequest, db: Session = Depends(get_db)):
    if not req.message.strip():
        raise HTTPException(400, "message is empty")
    return chat_answer(db, req.message, req.context or {})

# Sources CRUD
@app.get("/api/sources", response_model=list[SourceOut])
def list_sources(db: Session = Depends(get_db)):
    sources = db.execute(select(Source).order_by(Source.level, Source.state, Source.id)).scalars().all()
    out = []
    for s in sources:
        out.append(SourceOut(
            id=s.id, name=s.name, level=s.level, state=s.state, type=s.type, url=s.url,
            enabled=s.enabled, tags=split_csv(s.tags), polling_minutes=s.polling_minutes,
            last_fetch_at=s.last_fetch_at, last_fetch_status=s.last_fetch_status, last_error=s.last_error
        ))
    return out

@app.post("/api/sources", response_model=SourceOut)
def create_source(payload: SourceIn, db: Session = Depends(get_db)):
    if db.get(Source, payload.id):
        raise HTTPException(409, "source id already exists")
    s = Source(
        id=payload.id,
        name=payload.name,
        level=payload.level,
        state=payload.state,
        type=payload.type,
        url=payload.url,
        enabled=payload.enabled,
        tags=join_csv(payload.tags),
        polling_minutes=payload.polling_minutes,
        params_json=json.dumps(payload.params, ensure_ascii=False),
        items_path=payload.items_path or "",
        mapping_json=json.dumps(payload.mapping, ensure_ascii=False),
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return SourceOut(
        id=s.id, name=s.name, level=s.level, state=s.state, type=s.type, url=s.url,
        enabled=s.enabled, tags=split_csv(s.tags), polling_minutes=s.polling_minutes,
        last_fetch_at=s.last_fetch_at, last_fetch_status=s.last_fetch_status, last_error=s.last_error
    )

@app.patch("/api/sources/{source_id}", response_model=SourceOut)
def update_source(source_id: str, payload: dict, db: Session = Depends(get_db)):
    s = db.get(Source, source_id)
    if not s:
        raise HTTPException(404, "not found")
    for k in ("name","level","state","type","url","enabled","polling_minutes"):
        if k in payload:
            setattr(s, k, payload[k])
    if "tags" in payload and isinstance(payload["tags"], list):
        s.tags = join_csv(payload["tags"])
    if "params" in payload and isinstance(payload["params"], dict):
        s.params_json = json.dumps(payload["params"], ensure_ascii=False)
    if "items_path" in payload:
        s.items_path = str(payload["items_path"] or "")
    if "mapping" in payload and isinstance(payload["mapping"], dict):
        s.mapping_json = json.dumps(payload["mapping"], ensure_ascii=False)
    db.commit()
    db.refresh(s)
    return SourceOut(
        id=s.id, name=s.name, level=s.level, state=s.state, type=s.type, url=s.url,
        enabled=s.enabled, tags=split_csv(s.tags), polling_minutes=s.polling_minutes,
        last_fetch_at=s.last_fetch_at, last_fetch_status=s.last_fetch_status, last_error=s.last_error
    )

# Alerts CRUD
@app.get("/api/alerts", response_model=list[AlertOut])
def list_alerts(db: Session = Depends(get_db)):
    alerts = db.execute(select(Alert).order_by(Alert.enabled.desc(), Alert.id.desc())).scalars().all()
    out = []
    for a in alerts:
        out.append(AlertOut(
            id=a.id, name=a.name, query=a.query, level=a.level, state=a.state, topic=a.topic, enabled=a.enabled,
            email_to=[x.strip() for x in (a.email_to or "").split(",") if x.strip()],
            webhook_url=a.webhook_url or "",
            last_run_at=a.last_run_at
        ))
    return out

@app.post("/api/alerts", response_model=AlertOut)
def create_alert(payload: AlertIn, db: Session = Depends(get_db)):
    a = Alert(
        name=payload.name,
        query=payload.query or "",
        level=payload.level or "Alle",
        state=payload.state or "",
        topic=payload.topic or "",
        enabled=payload.enabled,
        email_to=join_csv(payload.email_to),
        webhook_url=payload.webhook_url or "",
    )
    db.add(a)
    db.commit()
    db.refresh(a)
    return AlertOut(
        id=a.id, name=a.name, query=a.query, level=a.level, state=a.state, topic=a.topic, enabled=a.enabled,
        email_to=[x.strip() for x in (a.email_to or "").split(",") if x.strip()],
        webhook_url=a.webhook_url or "",
        last_run_at=a.last_run_at
    )

@app.patch("/api/alerts/{alert_id}", response_model=AlertOut)
def update_alert(alert_id: int, payload: dict, db: Session = Depends(get_db)):
    a = db.get(Alert, alert_id)
    if not a:
        raise HTTPException(404, "not found")
    for k in ("name","query","level","state","topic","enabled","webhook_url"):
        if k in payload:
            setattr(a, k, payload[k])
    if "email_to" in payload and isinstance(payload["email_to"], list):
        a.email_to = join_csv(payload["email_to"])
    db.commit()
    db.refresh(a)
    return AlertOut(
        id=a.id, name=a.name, query=a.query, level=a.level, state=a.state, topic=a.topic, enabled=a.enabled,
        email_to=[x.strip() for x in (a.email_to or "").split(",") if x.strip()],
        webhook_url=a.webhook_url or "",
        last_run_at=a.last_run_at
    )


@app.get("/api/topics")
def list_topics():
    cfg = load_topics()
    return [t.get("topic") for t in cfg if t.get("topic")]


@app.get("/healthz")
def healthz():
    return {"ok": True, "app": settings.APP_NAME}
