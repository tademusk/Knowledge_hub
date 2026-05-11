from fastapi import FastAPI

from app.web.routes import router as web_router


app = FastAPI(title="Knowledge Hub (MVP)")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


app.include_router(web_router)
