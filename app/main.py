import logging
from urllib.parse import urlparse

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.db.init import init_db
from app.db import models  # noqa: F401
from app.web.routes import router as web_router
from app.settings import settings


app = FastAPI(title="Knowledge Hub (MVP)")

app.mount("/static", StaticFiles(directory="app/web/static"), name="static")


@app.on_event("startup")
def _startup() -> None:
    logging.basicConfig(
        level=getattr(logging, (getattr(settings, "log_level", None) or "INFO").upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    init_db()


@app.get("/health")
def health() -> dict:
    base = settings.openai_base_url
    host = ""
    try:
        host = urlparse(base).netloc
    except Exception:
        host = ""
    return {
        "status": "ok",
        "openai_configured": bool(settings.openai_api_key),
        "llm_base_host": host,
        "ingest_source": settings.ingest_source,
    }


app.include_router(web_router)
