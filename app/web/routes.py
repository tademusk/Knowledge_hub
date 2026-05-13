from datetime import datetime, timedelta
import logging

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse
from fastapi.responses import HTMLResponse
from fastapi.responses import Response
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.models import Paper, Report
from app.db.session import get_db
from app.ingest.pipeline import run_ingest
from app.reports.generator import generate_report
from app.reports.utils import safe_resolve_under
from app.settings import settings

import httpx
from urllib.parse import urlparse


logger = logging.getLogger(__name__)

router = APIRouter()
templates = Jinja2Templates(directory="app/web/templates")


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    total_ingested = db.query(func.count(Paper.id)).scalar() or 0

    since = datetime.utcnow() - timedelta(days=1)
    ingested_today = (
        db.query(func.count(Paper.id))
        .filter(Paper.ingested_at >= since)
        .scalar()
        or 0
    )

    metrics = {"total_ingested": total_ingested, "ingested_today": ingested_today}

    last_ingest_at = db.query(func.max(Paper.ingested_at)).scalar()

    return templates.TemplateResponse(
        "dashboard.html",
        {"request": request, "metrics": metrics, "last_ingest_at": last_ingest_at},
    )


@router.post("/ingest/run")
def ingest_run(db: Session = Depends(get_db)) -> dict:
    try:
        logger.info("ingest_start source=%s", settings.ingest_source)
        result = run_ingest(db)
        logger.info(
            "ingest_done source=%s fetched=%s inserted=%s skipped_existing=%s",
            settings.ingest_source,
            result.fetched,
            result.inserted,
            result.skipped_existing,
        )
        return {
            "ok": True,
            "fetched": result.fetched,
            "inserted": result.inserted,
            "skipped_existing": result.skipped_existing,
            "source": settings.ingest_source,
        }
    except Exception as e:
        logger.exception("ingest_failed source=%s", settings.ingest_source)
        return {"ok": False, "error": str(e)}


@router.post("/reports/{window}")
def generate_report_route(window: str, db: Session = Depends(get_db)) -> dict:
    if window not in {"1d", "7d", "1m", "3m", "6m", "1y"}:
        return {"ok": False, "error": "unsupported window"}
    try:
        logger.info(
            "report_generate_start window=%s openai_configured=%s model=%s",
            window,
            bool(settings.openai_api_key),
            settings.openai_model,
        )
        row = generate_report(db, window=window)
        logger.info("report_generate_done window=%s report_id=%s", window, row.id)
        return {
            "ok": True,
            "window": window,
            "report_url": f"/reports/view/{row.id}",
            "report_id": row.id,
            "openai_configured": bool(settings.openai_api_key),
            "openai_model": settings.openai_model,
        }
    except Exception as e:
        logger.exception("report_generate_failed window=%s", window)
        return {"ok": False, "error": str(e)}


@router.get("/reports/view/{report_id}")
def view_report(report_id: int, db: Session = Depends(get_db)):
    row = db.query(Report).filter_by(id=report_id).first()
    if not row:
        return HTMLResponse("Report not found", status_code=404)
    try:
        path = safe_resolve_under(settings.data_dir, row.report_path)
    except Exception:
        return HTMLResponse("Invalid report path", status_code=400)
    return FileResponse(path, media_type="text/html")


@router.get("/papers/pdf/{arxiv_id}")
def paper_pdf(arxiv_id: str, db: Session = Depends(get_db)):
    row = db.query(Paper).filter_by(arxiv_id=arxiv_id).first()
    if not row or not row.pdf_url:
        return Response(content=b"PDF not found", status_code=404, media_type="text/plain")

    try:
        u = urlparse(row.pdf_url)
        host = (u.netloc or "").lower()
        if not (host.endswith("arxiv.org") or host.endswith("export.arxiv.org")):
            return Response(content=b"Unsupported PDF host", status_code=400, media_type="text/plain")
    except Exception:
        return Response(content=b"Invalid PDF URL", status_code=400, media_type="text/plain")

    try:
        r = httpx.get(row.pdf_url, timeout=60.0, follow_redirects=True)
        r.raise_for_status()
        ct = r.headers.get("content-type") or "application/pdf"
        return Response(content=r.content, media_type=ct)
    except Exception as e:
        logger.exception("paper_pdf_fetch_failed arxiv_id=%s", arxiv_id)
        return Response(content=str(e).encode("utf-8"), status_code=502, media_type="text/plain")
