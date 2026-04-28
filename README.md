# Sozialpolitik Monitor (MVP)

Ein link-basiertes Monitoring-System für sozialpolitische Entwicklungen (Bund & Länder):
- RSS/Atom + JSON APIs + optional HTML-Watch
- Suche (SQLite FTS) + Chat (RAG, optional mit LLM)
- Alerts (E-Mail/Webhook)

## Start
1) Backend starten: `backend/README.md`
2) Frontend starten: `frontend/README.md`

## Wichtig (Praxis)
- respektiere `robots.txt` und Nutzungsbedingungen
- setze einen sauberen `USER_AGENT` inkl. Kontaktadresse
- sichere sensible Konfigurationen (Keys/SMTP) per `.env`
