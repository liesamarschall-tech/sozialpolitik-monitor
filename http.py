from __future__ import annotations

import typer
import uvicorn
from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session

from .config import settings
from .db import engine, init_fts, SessionLocal
from .models import Base
from .ingest.pipeline import load_sources_from_yaml, upsert_sources, ingest_once
from .alerts.runner import run_alerts

app = typer.Typer(add_completion=False)

@app.command()
def init_db():
    """Erstellt Tabellen + FTS, lädt sources.yaml in die DB."""
    Base.metadata.create_all(bind=engine)
    init_fts()
    db: Session = SessionLocal()
    try:
        cfg = load_sources_from_yaml()
        upsert_sources(db, cfg)
    finally:
        db.close()
    typer.echo("DB initialisiert und Quellen geladen.")

@app.command()
def ingest(force: bool = typer.Option(False, help="alle Quellen pollen, unabhängig vom Intervall")):
    """Holt neue Einträge aus Quellen und speichert sie."""
    db: Session = SessionLocal()
    try:
        stats = ingest_once(db, force=force)
        typer.echo(stats)
    finally:
        db.close()

@app.command()
def run_alerts_cmd():
    """Prüft Alerts und versendet ggf. Benachrichtigungen."""
    db: Session = SessionLocal()
    try:
        out = run_alerts(db)
        typer.echo(out)
    finally:
        db.close()

@app.command()
def serve(host: str = "127.0.0.1", port: int = 8000):
    """Startet FastAPI."""
    uvicorn.run("app.main:app", host=host, port=port, reload=True)

@app.command()
def worker():
    """Dauerprozess: Ingestion + Alerts in festen Intervallen."""
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(lambda: ingest(force=False), "interval", minutes=settings.DEFAULT_POLLING_MINUTES, id="ingest")
    scheduler.add_job(lambda: run_alerts_cmd(), "interval", minutes=settings.ALERTS_POLLING_MINUTES, id="alerts")
    scheduler.start()
    typer.echo("Worker läuft. Abbruch mit Ctrl+C.")
    try:
        import time
        while True:
            time.sleep(3)
    except KeyboardInterrupt:
        scheduler.shutdown()

if __name__ == "__main__":
    app()
