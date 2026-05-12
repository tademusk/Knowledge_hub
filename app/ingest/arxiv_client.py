from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import time
from typing import Iterable

import feedparser
import httpx

from app.settings import settings


ARXIV_API_URL = "https://export.arxiv.org/api/query"


@dataclass(frozen=True)
class ArxivPaper:
    arxiv_id: str
    title: str
    abstract: str | None
    authors: list[str]
    categories: list[str]
    primary_category: str | None
    published_at: datetime | None
    pdf_url: str | None
    abs_url: str | None


def _parse_arxiv_id(abs_url: str | None) -> str | None:
    if not abs_url:
        return None
    # Example: http://arxiv.org/abs/2401.01234v2
    parts = abs_url.rstrip("/").split("/")
    if not parts:
        return None
    return parts[-1]


def _pick_pdf_url(entry) -> str | None:
    for link in getattr(entry, "links", []) or []:
        href = getattr(link, "href", None)
        title = getattr(link, "title", "")
        if href and str(title).lower() == "pdf":
            return str(href)
    # fallback: derive from abs url
    abs_url = getattr(entry, "id", None)
    if abs_url and "/abs/" in abs_url:
        return abs_url.replace("/abs/", "/pdf/") + ".pdf"
    return None


def _parse_entry(entry) -> ArxivPaper | None:
    abs_url = getattr(entry, "id", None)
    arxiv_id = _parse_arxiv_id(abs_url)
    if not arxiv_id:
        return None

    title = (getattr(entry, "title", "") or "").replace("\n", " ").strip()
    abstract = (getattr(entry, "summary", None) or None)
    if isinstance(abstract, str):
        abstract = abstract.replace("\n", " ").strip()

    authors = [a.name for a in (getattr(entry, "authors", []) or []) if getattr(a, "name", None)]
    categories = [t.term for t in (getattr(entry, "tags", []) or []) if getattr(t, "term", None)]

    primary_category = None
    pc = getattr(entry, "arxiv_primary_category", None)
    if pc and getattr(pc, "term", None):
        primary_category = pc.term

    published_at = None
    published_raw = getattr(entry, "published", None)
    if published_raw:
        try:
            # Example: 2024-01-03T18:21:00Z
            published_at = datetime.strptime(published_raw, "%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            published_at = None

    pdf_url = _pick_pdf_url(entry)

    return ArxivPaper(
        arxiv_id=arxiv_id,
        title=title,
        abstract=abstract,
        authors=authors,
        categories=categories,
        primary_category=primary_category,
        published_at=published_at,
        pdf_url=pdf_url,
        abs_url=abs_url,
    )


def build_query(search_query: str, since_year: int = 2020) -> str:
    # arXiv supports submittedDate range in the search query.
    # Format: submittedDate:[YYYYMMDDhhmm TO YYYYMMDDhhmm]
    start = f"{since_year}01010000"
    end = "300001010000"
    date_filter = f"submittedDate:[{start} TO {end}]"
    return f"({search_query}) AND {date_filter}"


def fetch_arxiv(
    *,
    search_query: str,
    max_results: int = 50,
    start: int = 0,
    sort_by: str = "submittedDate",
    sort_order: str = "descending",
    since_year: int = 2020,
    timeout_s: float = 60.0,
    max_retries: int = 6,
) -> list[ArxivPaper]:
    query = build_query(search_query, since_year=since_year)
    params = {
        "search_query": query,
        "start": start,
        "max_results": max_results,
        "sortBy": sort_by,
        "sortOrder": sort_order,
    }

    headers = {"User-Agent": f"knowledge-hub-mvp/0.1 (local; contact: {settings.arxiv_contact})"}

    last_err: Exception | None = None
    with httpx.Client(timeout=timeout_s, headers=headers) as client:
        for attempt in range(max_retries + 1):
            try:
                resp = client.get(ARXIV_API_URL, params=params)
                resp.raise_for_status()
                feed = feedparser.parse(resp.text)
                break
            except httpx.HTTPStatusError as e:
                last_err = e
                status = e.response.status_code
                if status == 429 and attempt < max_retries:
                    # Back off for arXiv rate limiting.
                    retry_after = e.response.headers.get("retry-after")
                    if retry_after and retry_after.isdigit():
                        time.sleep(min(float(retry_after), 30.0))
                    else:
                        time.sleep(min(1.0 * (2**attempt), 30.0))
                    continue
                raise
        else:
            if last_err:
                raise last_err
            raise RuntimeError("arXiv fetch failed")

    papers: list[ArxivPaper] = []
    for entry in getattr(feed, "entries", []) or []:
        parsed = _parse_entry(entry)
        if parsed:
            papers.append(parsed)
    return papers
