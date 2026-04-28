from __future__ import annotations

import datetime as dt
from typing import Any
from dateutil import parser as dateparser

def get_path(obj: Any, path: str) -> Any:
    cur = obj
    for part in (path or "").split("."):
        part = part.strip()
        if not part:
            continue
        if isinstance(cur, dict):
            cur = cur.get(part)
        else:
            return None
    return cur

def map_item(obj: dict, mapping: dict) -> dict:
    def pick(path: str):
        cur = obj
        for part in (path or "").split("."):
            if isinstance(cur, dict):
                cur = cur.get(part)
            else:
                return None
        return cur

    title = pick(mapping.get("title", "title")) or ""
    url = pick(mapping.get("url", "url")) or ""
    raw_date = pick(mapping.get("date", "date")) or ""
    text = pick(mapping.get("text", "text")) or ""
    _id = pick(mapping.get("id", "id")) or ""

    # parse date
    d = None
    if raw_date:
        try:
            d = dateparser.parse(str(raw_date))
            if d and not d.tzinfo:
                d = d.replace(tzinfo=dt.timezone.utc)
        except Exception:
            d = None
    if not d:
        d = dt.datetime.now(dt.timezone.utc)

    return {
        "remote_id": str(_id) if _id else "",
        "title": str(title).strip(),
        "url": str(url).strip(),
        "date": d.astimezone(dt.timezone.utc),
        "text_hint": str(text).strip(),
        "raw": obj,
    }
