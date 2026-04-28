from __future__ import annotations

import re
from typing import Tuple
import trafilatura
import httpx
from pypdf import PdfReader
from io import BytesIO

def extract_text_from_html(html: str, url: str = "") -> str:
    # trafilatura liefert oft gutes Clean-Text Ergebnis
    try:
        text = trafilatura.extract(html, url=url, include_comments=False, include_tables=False)
        return (text or "").strip()
    except Exception:
        return ""

def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    try:
        reader = PdfReader(BytesIO(pdf_bytes))
        out = []
        for page in reader.pages[:80]:  # safety cap
            out.append(page.extract_text() or "")
        return "\n".join(out).strip()
    except Exception:
        return ""

def fetch_and_extract(url: str, http: httpx.Client) -> Tuple[str, str]:
    """Returns (text, detected_type)"""
    r = http.get(url)
    r.raise_for_status()
    ctype = (r.headers.get("content-type") or "").lower()
    if "pdf" in ctype or url.lower().endswith(".pdf"):
        return extract_text_from_pdf(r.content), "pdf"
    return extract_text_from_html(r.text, url=url), "html"

def guess_doc_type(url: str, title: str) -> str:
    u = url.lower()
    t = (title or "").lower()
    if "drucksache" in t or "drucksachen" in t:
        return "Drucksache"
    if "plenarprotokoll" in t or "plenar" in t:
        return "Plenarprotokoll"
    if "presse" in t or "mitteilung" in t:
        return "Pressemitteilung"
    if u.endswith(".pdf"):
        return "PDF"
    return "Meldung"
