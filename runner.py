from __future__ import annotations

import httpx
from ..config import settings

class LLMError(RuntimeError):
    pass

def _openai_compat_chat(messages: list[dict], temperature: float = 0.2) -> str:
    if not settings.LLM_API_KEY:
        raise LLMError("LLM_API_KEY fehlt.")
    url = settings.LLM_BASE_URL.rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {settings.LLM_API_KEY}"}
    payload = {
        "model": settings.LLM_MODEL,
        "temperature": temperature,
        "messages": messages,
    }
    with httpx.Client(timeout=60) as c:
        r = c.post(url, headers=headers, json=payload)
        if r.status_code >= 400:
            raise LLMError(f"LLM HTTP {r.status_code}: {r.text[:500]}")
        data = r.json()
        return (data.get("choices") or [{}])[0].get("message", {}).get("content", "") or ""

def _ollama_chat(messages: list[dict], temperature: float = 0.2) -> str:
    # Ollama /api/chat
    url = settings.OLLAMA_BASE_URL.rstrip("/") + "/api/chat"
    payload = {
        "model": settings.OLLAMA_MODEL,
        "messages": messages,
        "options": {"temperature": temperature},
        "stream": False,
    }
    with httpx.Client(timeout=120) as c:
        r = c.post(url, json=payload)
        if r.status_code >= 400:
            raise LLMError(f"Ollama HTTP {r.status_code}: {r.text[:500]}")
        data = r.json()
        return (data.get("message") or {}).get("content", "") or ""

def chat(messages: list[dict], temperature: float | None = None) -> str:
    provider = (settings.LLM_PROVIDER or "none").lower()
    temp = settings.LLM_TEMPERATURE if temperature is None else temperature
    if provider == "none":
        raise LLMError("LLM_PROVIDER=none")
    if provider == "openai_compat":
        return _openai_compat_chat(messages, temperature=temp)
    if provider == "ollama":
        return _ollama_chat(messages, temperature=temp)
    raise LLMError(f"Unbekannter LLM_PROVIDER: {provider}")
