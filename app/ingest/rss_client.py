from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import feedparser
import httpx

from app.settings import settings


def _rss_url(category: str) -> str:
    return f"https://arxiv.org/rss/{category}"


@dataclass(frozen=True)
class RssPaper:
    arxiv_id: str
    title: str
    abstract: str | None
    authors: list[str]
    categories: list[str]
    primary_category: str | None
    published_at: datetime | None
    pdf_url: str | None
    abs_url: str | None


def _parse_arxiv_id(url: str | None) -> str | None:
    if not url:
        return None
    parts = url.rstrip("/").split("/")
    if not parts:
        return None
    return parts[-1]


def _parse_published(entry) -> datetime | None:
    # RSS uses published_parsed when available.
    tp = getattr(entry, "published_parsed", None)
    if tp:
        try:
            return datetime(*tp[:6])
        except Exception:
            return None
    raw = getattr(entry, "published", None)
    if raw:
        for fmt in (
            "%a, %d %b %Y %H:%M:%S %z",
            "%a, %d %b %Y %H:%M:%S %Z",
        ):
            try:
                return datetime.strptime(raw, fmt)
            except ValueError:
                continue
    return None


def _pick_pdf_url(abs_url: str | None) -> str | None:
    if not abs_url:
        return None
    if "/abs/" in abs_url:
        return abs_url.replace("/abs/", "/pdf/") + ".pdf"
    return None


def _parse_entry(entry, category: str) -> RssPaper | None:
    abs_url = getattr(entry, "link", None) or getattr(entry, "id", None)
    arxiv_id = _parse_arxiv_id(abs_url)
    if not arxiv_id:
        return None

    title = (getattr(entry, "title", "") or "").replace("\n", " ").strip()
    abstract = (getattr(entry, "summary", None) or None)
    if isinstance(abstract, str):
        abstract = abstract.replace("\n", " ").strip()

    # arXiv RSS often does not include authors in a consistent field; keep best-effort.
    authors: list[str] = []
    for a in (getattr(entry, "authors", []) or []):
        name = getattr(a, "name", None)
        if name:
            authors.append(str(name))

    published_at = _parse_published(entry)
    pdf_url = _pick_pdf_url(abs_url)

    return RssPaper(
        arxiv_id=arxiv_id,
        title=title,
        abstract=abstract,
        authors=authors,
        categories=[category],
        primary_category=category,
        published_at=published_at,
        pdf_url=pdf_url,
        abs_url=abs_url,
    )


def fetch_rss(*, categories: list[str], max_per_feed: int = 25, timeout_s: float = 30.0) -> list[RssPaper]:
    headers = {"User-Agent": f"knowledge-hub-mvp/0.1 (rss; contact: {settings.arxiv_contact})"}
    out: list[RssPaper] = []

    with httpx.Client(timeout=timeout_s, headers=headers, follow_redirects=True) as client:
        for cat in categories:
            cat = cat.strip()
            if not cat:
                continue
            url = _rss_url(cat)
            resp = client.get(url)
            resp.raise_for_status()
            feed = feedparser.parse(resp.text)
            entries = getattr(feed, "entries", []) or []
            for entry in entries[:max_per_feed]:
                parsed = _parse_entry(entry, cat)
                if parsed:
                    out.append(parsed)

    return out
