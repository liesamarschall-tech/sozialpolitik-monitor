from __future__ import annotations

import datetime as dt
from sqlalchemy import text, select
from sqlalchemy.orm import Session
from ..models import Item
from ..utils import split_csv

def search_items(
    db: Session,
    query: str,
    level: str = "Alle",
    state: str = "",
    topic: str = "",
    limit: int = 50,
) -> list[Item]:
    # FTS query: wenn leer -> newest items
    if not query.strip():
        q = select(Item).order_by(Item.date.desc()).limit(limit)
        if level in ("Bund", "Land"):
            q = q.where(Item.level == level)
        if state:
            q = q.where(Item.state == state)
        if topic:
            q = q.where(Item.topics.like(f"%{topic}%"))
        return list(db.execute(q).scalars().all())

    sql = text("""
        SELECT i.*
        FROM items_fts f
        JOIN items i ON i.id = f.item_id
        WHERE items_fts MATCH :q
        ORDER BY bm25(items_fts) ASC
        LIMIT :lim
    """)
    rows = db.execute(sql, {"q": query, "lim": limit}).mappings().all()
    # rows -> ORM Items: easiest by ids
    ids = [r["id"] for r in rows if "id" in r]
    if not ids:
        return []
    items = db.execute(select(Item).where(Item.id.in_(ids))).scalars().all()
    # preserve order
    by_id = {it.id: it for it in items}
    ordered = [by_id[i] for i in ids if i in by_id]

    def ok(it: Item) -> bool:
        if level in ("Bund", "Land") and it.level != level:
            return False
        if state and (it.state or "") != state:
            return False
        if topic and topic not in split_csv(it.topics):
            return False
        return True

    return [it for it in ordered if ok(it)]
