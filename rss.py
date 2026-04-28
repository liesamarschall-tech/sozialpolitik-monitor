from __future__ import annotations
import httpx
from ..config import settings

def client() -> httpx.Client:
    return httpx.Client(
        timeout=httpx.Timeout(25.0),
        follow_redirects=True,
        headers={"User-Agent": settings.USER_AGENT},
    )
