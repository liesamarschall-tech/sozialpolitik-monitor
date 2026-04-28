from __future__ import annotations

import datetime as dt
import feedparser
from dateutil import parser as dateparser
from typing import Iterable

def parse_rss(feed_url: str, content: str) -> list[dict]:
    parsed = feedparser.parse(content)
    out = []
    for e in parsed.entries or []:
        title = getattr(e, "title", "") or ""
        link = getattr(e, "link", "") or ""
        published = getattr(e, "published", None) or getattr(e, "updated", None)
        if published:
            try:
                d = dateparser.parse(published)
                if not d.tzinfo:
                    d = d.replace(tzinfo=dt.timezone.utc)
            except Exception:
                d = dt.datetime.now(dt.timezone.utc)
        else:
            d = dt.datetime.now(dt.timezone.utc)

        summary = getattr(e, "summary", "") or getattr(e, "description", "") or ""
        out.append({
            "title": title.strip(),
            "url": link.strip(),
            "date": d.astimezone(dt.timezone.utc),
            "summary_raw": summary.strip(),
            "raw": e,
        })
    return out
