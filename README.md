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

## LLM summaries (Groq)

The report "Key themes" summaries use an OpenAI-compatible chat completions API.

To use Groq, set these env vars before running Docker:

```bash
export KNOWLEDGE_HUB_OPENAI_API_KEY="gsk_..."
export KNOWLEDGE_HUB_OPENAI_BASE_URL="https://api.groq.com/openai/v1"
export KNOWLEDGE_HUB_OPENAI_MODEL="llama-3.1-8b-instant"

docker compose up -d --build
```

Then generate a report in the UI. If you hit rate limits/quota, the report will show the HTTP error code and the server logs will have details.

## Project docs
- MVP requirements: `mvp_requirements.md`
- PRD baseline: `requirements.md`
