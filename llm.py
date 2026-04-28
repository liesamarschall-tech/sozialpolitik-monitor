from __future__ import annotations

import datetime as dt
import json
from typing import Any
import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import Source, Item
from ..utils import stable_id, canonicalize_url, split_csv, join_csv
from .http import client
from .rss import parse_rss
from .json_api import get_path, map_item
from .extract import fetch_and_extract, guess_doc_type
from .topics import load_topics, tag_topics

def load_sources_from_yaml() -> list[dict]:
    with open(settings.SOURCES_FILE, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or []

def upsert_sources(db: Session, sources_cfg: list[dict]) -> int:
    n = 0
    for s in sources_cfg:
        sid = s["id"]
        src = db.get(Source, sid)
        if not src:
            src = Source(
                id=sid,
                name=s.get("name", sid),
                level=s.get("level", ""),
                state=s.get("state"),
                type=s.get("type", "rss"),
                url=s.get("url", ""),
                enabled=bool(s.get("enabled", True)),
                tags=join_csv(s.get("tags") or []),
                polling_minutes=int(s.get("polling_minutes") or settings.DEFAULT_POLLING_MINUTES),
                params_json=json.dumps(s.get("params") or {}, ensure_ascii=False),
                items_path=s.get("items_path", "") or "",
                mapping_json=json.dumps(s.get("mapping") or {}, ensure_ascii=False),
            )
            db.add(src)
            n += 1
        else:
            # update mutable fields
            src.name = s.get("name", src.name)
            src.level = s.get("level", src.level)
            src.state = s.get("state", src.state)
            src.type = s.get("type", src.type)
            src.url = s.get("url", src.url)
            src.enabled = bool(s.get("enabled", src.enabled))
            src.tags = join_csv(s.get("tags") or split_csv(src.tags))
            src.polling_minutes = int(s.get("polling_minutes") or src.polling_minutes)
            src.params_json = json.dumps(s.get("params") or json.loads(src.params_json or "{}"), ensure_ascii=False)
            src.items_path = s.get("items_path", src.items_path) or ""
            src.mapping_json = json.dumps(s.get("mapping") or json.loads(src.mapping_json or "{}"), ensure_ascii=False)
            src.updated_at = dt.datetime.now(dt.timezone.utc)
    db.commit()
    return n

def should_poll(src: Source) -> bool:
    if not src.enabled:
        return False
    if not src.last_fetch_at:
        return True
    delta = dt.datetime.now(dt.timezone.utc) - src.last_fetch_at
    return delta.total_seconds() >= (src.polling_minutes * 60)

def ingest_once(db: Session, force: bool = False) -> dict:
    http = client()
    topics_cfg = load_topics()
    stats = {"sources_polled": 0, "items_new": 0, "items_seen": 0, "errors": 0}

    sources = db.execute(select(Source)).scalars().all()
    for src in sources:
        if not force and not should_poll(src):
            continue

        stats["sources_polled"] += 1
        try:
            now = dt.datetime.now(dt.timezone.utc)
            if src.type == "rss":
                r = http.get(src.url)
                r.raise_for_status()
                entries = parse_rss(src.url, r.text)
                stats["items_seen"] += len(entries)

                for e in entries:
                    url = canonicalize_url(e["url"])
                    item_id = stable_id(src.id, url)
                    if db.get(Item, item_id):
                        continue

                    # Try to fetch full text (best-effort)
                    text, _dtype = ("", "")
                    try:
                        if url:
                            text, _dtype = fetch_and_extract(url, http)
                    except Exception:
                        text = ""

                    topics = tag_topics(e["title"], text or e["summary_raw"], topics_cfg)
                    doc_type = guess_doc_type(url, e["title"])

                    it = Item(
                        id=item_id,
                        source_id=src.id,
                        title=e["title"],
                        date=e["date"],
                        publisher=src.name,
                        level=src.level,
                        state=src.state,
                        doc_type=doc_type,
                        topics=join_csv(topics),
                        summary=(e["summary_raw"] or "")[:2000],
                        url=e["url"],
                        canonical_url=url,
                        text=(text or "")[:200000],
                        raw_json=json.dumps({"feed_entry": str(e["raw"])}, ensure_ascii=False)[:200000],
                    )
                    db.add(it)
                    stats["items_new"] += 1

            elif src.type == "json":
                params = json.loads(src.params_json or "{}")
                r = http.get(src.url, params=params)
                r.raise_for_status()
                data = r.json()
                items = get_path(data, src.items_path) if src.items_path else data
                if isinstance(items, dict):
                    items = list(items.values())
                if not isinstance(items, list):
                    items = []

                mapping = json.loads(src.mapping_json or "{}")
                stats["items_seen"] += len(items)

                for obj in items:
                    if not isinstance(obj, dict):
                        continue
                    m = map_item(obj, mapping)
                    url = canonicalize_url(m["url"])
                    item_id = m["remote_id"] or stable_id(src.id, url or m["title"], str(m["date"]))

                    if db.get(Item, item_id):
                        continue

                    text = m.get("text_hint", "")
                    if url and not text:
                        try:
                            text, _dtype = fetch_and_extract(url, http)
                        except Exception:
                            text = ""

                    topics = tag_topics(m["title"], text, topics_cfg)
                    doc_type = guess_doc_type(url, m["title"])

                    it = Item(
                        id=item_id,
                        source_id=src.id,
                        title=m["title"],
                        date=m["date"],
                        publisher=src.name,
                        level=src.level,
                        state=src.state,
                        doc_type=doc_type,
                        topics=join_csv(topics),
                        summary=(text or "")[:800] if text else "",
                        url=m["url"],
                        canonical_url=url,
                        text=(text or "")[:200000],
                        raw_json=json.dumps(obj, ensure_ascii=False)[:200000],
                    )
                    db.add(it)
                    stats["items_new"] += 1

            elif src.type == "html_watch":
                # Minimal: extrahiere Text, bilde Hash; wenn neu, Item erzeugen
                r = http.get(src.url)
                r.raise_for_status()
                extracted, _dtype = fetch_and_extract(src.url, http)
                extracted = (extracted or "").strip()
                if not extracted:
                    raise RuntimeError("Kein Text extrahiert (html_watch).")

                url = canonicalize_url(src.url)
                item_id = stable_id(src.id, url, str(hash(extracted)))

                if not db.get(Item, item_id):
                    topics = tag_topics(src.name, extracted, topics_cfg)
                    it = Item(
                        id=item_id,
                        source_id=src.id,
                        title=f"Änderung erkannt: {src.name}",
                        date=dt.datetime.now(dt.timezone.utc),
                        publisher=src.name,
                        level=src.level,
                        state=src.state,
                        doc_type="HTML Watch",
                        topics=join_csv(topics),
                        summary=extracted[:1200],
                        url=src.url,
                        canonical_url=url,
                        text=extracted[:200000],
                        raw_json=json.dumps({"type": "html_watch"}, ensure_ascii=False),
                    )
                    db.add(it)
                    stats["items_new"] += 1

            else:
                raise RuntimeError(f"Unbekannter source.type: {src.type}")

            src.last_fetch_at = dt.datetime.now(dt.timezone.utc)
            src.last_fetch_status = "ok"
            src.last_error = ""

            db.commit()

        except Exception as e:
            stats["errors"] += 1
            src.last_fetch_at = dt.datetime.now(dt.timezone.utc)
            src.last_fetch_status = "error"
            src.last_error = str(e)[:2000]
            db.commit()

    http.close()
    return stats
