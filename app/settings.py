from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="KNOWLEDGE_HUB_", env_file=".env", extra="ignore")

    db_path: str = "./data/knowledge_hub.sqlite3"
    data_dir: str = "./data"

    arxiv_query: str = (
        "(all:\"autonomous agent\" OR all:\"autonomous agents\" OR all:\"multi-agent\" OR all:\"agentic\" "
        "OR all:\"large language model\" OR all:LLM OR all:finance OR all:trading OR all:portfolio)"
    )
    arxiv_max_results: int = 20
    arxiv_contact: str = "local-dev"


settings = Settings()
