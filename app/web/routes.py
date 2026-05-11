from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates


router = APIRouter()
templates = Jinja2Templates(directory="app/web/templates")


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    # Placeholder metrics (wired to DB later)
    metrics = {
        "total_ingested": 0,
        "ingested_today": 0,
    }
    return templates.TemplateResponse("dashboard.html", {"request": request, "metrics": metrics})


@router.post("/reports/{window}")
def generate_report(window: str) -> dict:
    # Placeholder report generation (wired later)
    if window not in {"7d", "6m", "1y"}:
        return {"ok": False, "error": "unsupported window"}
    return {"ok": True, "window": window, "report_url": None}
