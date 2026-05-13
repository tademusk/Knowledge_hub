from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.classify.classifier import buckets_to_str, classify_into_buckets
from app.db.models import Paper
from app.ingest.arxiv_client import ArxivPaper, fetch_arxiv
from app.ingest.downloader import download_pdf
from app.ingest.rss_client import RssPaper, fetch_rss
from app.settings import settings


@dataclass(frozen=True)
class IngestResult:
    fetched: int
    inserted: int
    skipped_existing: int


def _authors_to_str(authors: list[str]) -> str | None:
    if not authors:
        return None
    return ", ".join(authors)


def _cats_to_str(cats: list[str]) -> str | None:
    if not cats:
        return None
    return ",".join(cats)


def upsert_papers(db: Session, papers: list[ArxivPaper]) -> IngestResult:
    inserted = 0
    skipped = 0
    inserted_rows: list[Paper] = []

    for p in papers:
        row = Paper(
            arxiv_id=p.arxiv_id,
            title=p.title,
            abstract=p.abstract,
            authors=_authors_to_str(p.authors),
            arxiv_primary_category=p.primary_category,
            arxiv_categories=_cats_to_str(p.categories),
            published_at=p.published_at,
            pdf_url=p.pdf_url,
            buckets=buckets_to_str(classify_into_buckets(title=p.title, abstract=p.abstract)),
        )
        db.add(row)
        try:
            db.flush()
        except IntegrityError:
            # Another ingest run inserted the same arxiv_id concurrently.
            db.rollback()
            skipped += 1
            continue
        inserted_rows.append(row)
        inserted += 1

    if inserted:
        db.commit()

        # Best-effort PDF download for newly inserted papers.
        if settings.download_pdfs:
            papers_dir = f"{settings.data_dir.rstrip('/')}/papers"
            for row in inserted_rows:
                if not row.pdf_url or row.pdf_path:
                    continue
                try:
                    row.pdf_path = download_pdf(pdf_url=row.pdf_url, arxiv_id=row.arxiv_id, dest_dir=papers_dir)
                except Exception:
                    # Keep ingestion robust; failures are retried on next run.
                    row.pdf_path = None
            db.commit()

    return IngestResult(fetched=len(papers), inserted=inserted, skipped_existing=skipped)


def upsert_rss_papers(db: Session, papers: list[RssPaper]) -> IngestResult:
    inserted = 0
    skipped = 0
    inserted_rows: list[Paper] = []

    for p in papers:
        row = Paper(
            arxiv_id=p.arxiv_id,
            title=p.title,
            abstract=p.abstract,
            authors=_authors_to_str(p.authors),
            arxiv_primary_category=p.primary_category,
            arxiv_categories=_cats_to_str(p.categories),
            published_at=p.published_at,
            pdf_url=p.pdf_url,
            buckets=buckets_to_str(classify_into_buckets(title=p.title, abstract=p.abstract)),
        )
        db.add(row)
        try:
            db.flush()
        except IntegrityError:
            db.rollback()
            skipped += 1
            continue
        inserted_rows.append(row)
        inserted += 1

    if inserted:
        db.commit()

        if settings.download_pdfs:
            papers_dir = f"{settings.data_dir.rstrip('/')}/papers"
            for row in inserted_rows:
                if not row.pdf_url or row.pdf_path:
                    continue
                try:
                    row.pdf_path = download_pdf(pdf_url=row.pdf_url, arxiv_id=row.arxiv_id, dest_dir=papers_dir)
                except Exception:
                    row.pdf_path = None
            db.commit()

    return IngestResult(fetched=len(papers), inserted=inserted, skipped_existing=skipped)


def run_ingest(db: Session) -> IngestResult:
    source = (settings.ingest_source or "rss").strip().lower()
    if source == "api":
        papers = fetch_arxiv(search_query=settings.arxiv_query, max_results=settings.arxiv_max_results)
        return upsert_papers(db, papers)

    cats = [c.strip() for c in (settings.rss_categories or "").split(",") if c.strip()]
    papers = fetch_rss(categories=cats, max_per_feed=settings.rss_max_per_feed)
    return upsert_rss_papers(db, papers)
