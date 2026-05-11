from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="KNOWLEDGE_HUB_", env_file=".env", extra="ignore")

    db_path: str = "./data/knowledge_hub.sqlite3"
    data_dir: str = "./data"


settings = Settings()
