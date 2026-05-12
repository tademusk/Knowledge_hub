from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.db.init import init_db
from app.db import models  # noqa: F401
from app.web.routes import router as web_router


app = FastAPI(title="Knowledge Hub (MVP)")

app.mount("/static", StaticFiles(directory="app/web/static"), name="static")


@app.on_event("startup")
def _startup() -> None:
    init_db()


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


app.include_router(web_router)
