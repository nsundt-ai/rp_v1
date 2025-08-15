from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    app_name: str = Field(default="Educational Assessment Research Platform")

    # Data layer
    database_url: str = Field(default="sqlite:///./data/app.db")

    # LLM provider settings (Phase 1 uses dummy provider by default)
    llm_provider: str = Field(default="dummy")  # dummy | openai | anthropic | vertex
    openai_api_key: str | None = Field(default=None)
    openai_model: str = Field(default="gpt-4o-mini")
    anthropic_api_key: str | None = Field(default=None)
    anthropic_model: str = Field(default="claude-3-5-sonnet-20240620")

    # Vertex/Gemini related (optional)
    vertex_project_id: str | None = Field(default=None)
    vertex_location: str = Field(default="us-central1")
    gemini_api_key: str | None = Field(default=None)

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


def get_settings() -> Settings:
    return Settings() 