from __future__ import annotations

import hashlib
import re
from urllib.parse import urlparse, urlunparse, parse_qsl, urlencode

def stable_id(*parts: str) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update((p or "").encode("utf-8"))
        h.update(b"\x1f")
    return h.hexdigest()[:32]

def canonicalize_url(url: str) -> str:
    try:
        u = urlparse(url.strip())
        # remove fragments; keep some tracking params out
        q = [(k, v) for k, v in parse_qsl(u.query, keep_blank_values=True)
             if not re.match(r"^(utm_|pk_|mc_)", k, re.I)]
        return urlunparse((u.scheme, u.netloc, u.path, "", urlencode(q, doseq=True), ""))
    except Exception:
        return url.strip()

def split_csv(s: str) -> list[str]:
    return [x.strip() for x in (s or "").split(",") if x.strip()]

def join_csv(xs: list[str]) -> str:
    return ", ".join([x.strip() for x in xs if x and x.strip()])
