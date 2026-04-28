from __future__ import annotations

import sqlite3
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from .config import settings

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {},
    future=True,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_fts():
    # FTS5 ist in den meisten SQLite-Builds verfügbar.
    # Wir indexieren title/text/summary/topics/publisher für schnelle Suche.
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE VIRTUAL TABLE IF NOT EXISTS items_fts USING fts5(
                item_id UNINDEXED,
                title,
                text,
                summary,
                topics,
                publisher,
                url,
                tokenize='unicode61'
            );
        """))
        # Trigger für Sync: insert/update/delete
        conn.execute(text("""
            CREATE TRIGGER IF NOT EXISTS items_ai AFTER INSERT ON items BEGIN
                INSERT INTO items_fts(item_id, title, text, summary, topics, publisher, url)
                VALUES (new.id, new.title, new.text, new.summary, new.topics, new.publisher, new.url);
            END;
        """))
        conn.execute(text("""
            CREATE TRIGGER IF NOT EXISTS items_ad AFTER DELETE ON items BEGIN
                DELETE FROM items_fts WHERE item_id = old.id;
            END;
        """))
        conn.execute(text("""
            CREATE TRIGGER IF NOT EXISTS items_au AFTER UPDATE ON items BEGIN
                DELETE FROM items_fts WHERE item_id = old.id;
                INSERT INTO items_fts(item_id, title, text, summary, topics, publisher, url)
                VALUES (new.id, new.title, new.text, new.summary, new.topics, new.publisher, new.url);
            END;
        """))
