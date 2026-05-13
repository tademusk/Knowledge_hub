from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="KNOWLEDGE_HUB_", env_file=".env", extra="ignore")

    log_level: str = "INFO"

    db_path: str = "./data/knowledge_hub.sqlite3"
    data_dir: str = "./data"

    # Ingestion
    ingest_source: str = "rss"  # rss | api

    # arXiv RSS ingestion
    rss_categories: str = "cs.AI,cs.LG,stat.ML,q-fin.TR,q-fin.CP,q-fin.PM"
    rss_max_per_feed: int = 5

    # Artifact downloads (PDFs) can be slow/rate-limited; keep optional.
    download_pdfs: bool = False

    arxiv_query: str = (
        "(all:\"autonomous agent\" OR all:\"autonomous agents\" OR all:\"multi-agent\" OR all:\"agentic\" "
        "OR all:\"large language model\" OR all:LLM OR all:finance OR all:trading OR all:portfolio)"
    )
    arxiv_max_results: int = 20
    arxiv_contact: str = "local-dev"

    # OpenAI (optional) for summaries
    openai_api_key: str | None = None
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"


settings = Settings()
