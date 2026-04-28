from __future__ import annotations

import yaml
from pathlib import Path
from ..config import settings

def load_topics() -> list[dict]:
    path = Path(settings.TOPICS_FILE)
    if not path.exists():
        return []
    return yaml.safe_load(path.read_text(encoding="utf-8")) or []

def tag_topics(title: str, text: str, topics_cfg: list[dict]) -> list[str]:
    hay = f"{title}\n{text}".lower()
    tagged = []
    for entry in topics_cfg:
        topic = entry.get("topic")
        kws = entry.get("keywords") or []
        score = 0
        for kw in kws:
            kw_l = str(kw).lower()
            if kw_l and kw_l in hay:
                score += 1
        if score >= 1 and topic:
            tagged.append(topic)
    # Stabil sortiert
    return sorted(set(tagged))
