from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.models import Paper, Report
from app.db.session import get_db
from app.ingest.pipeline import run_ingest
from app.reports.generator import generate_report
from app.reports.utils import safe_resolve_under
from app.settings import settings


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
        result = run_ingest(db)
        return {
            "ok": True,
            "fetched": result.fetched,
            "inserted": result.inserted,
            "skipped_existing": result.skipped_existing,
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


@router.post("/reports/{window}")
def generate_report_route(window: str, db: Session = Depends(get_db)) -> dict:
    if window not in {"1d", "7d", "1m", "3m", "6m", "1y"}:
        return {"ok": False, "error": "unsupported window"}
    try:
        row = generate_report(db, window=window)
        return {"ok": True, "window": window, "report_url": f"/reports/view/{row.id}", "report_id": row.id}
    except Exception as e:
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
