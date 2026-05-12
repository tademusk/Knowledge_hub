# Knowledge Hub (MVP)

Local-first AI-powered research knowledge hub for ingesting arXiv papers, organizing them into 3 research buckets, and generating short internal reports.

## Quickstart (local)

1) Create a virtual env and install deps:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

2) Run the app:

```bash
uvicorn app.main:app --reload
```

3) Open:
- http://127.0.0.1:8000/

## Quickstart (Docker)

```bash
docker compose up --build
```

Open:
- http://127.0.0.1:8000/

## Project docs
- MVP requirements: `mvp_requirements.md`
- PRD baseline: `requirements.md`
