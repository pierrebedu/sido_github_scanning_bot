from pathlib import Path
from typing import Literal

from pydantic import AnyHttpUrl, SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── GitHub (PAT + org / team / auteur — même méthode que to_erase_tests.py) ─
    github_token: SecretStr
    github_username: str
    github_org: str
    github_team_slug: str

    # ── LLM (LiteLLM) ────────────────────────────────────────────────────────
    llm_provider: Literal["ollama", "openai"] = "ollama"
    ollama_base_url: AnyHttpUrl = AnyHttpUrl("http://localhost:11434")
    ollama_model: str = "llama3.2"
    openai_api_key: SecretStr | None = None
    openai_model: str = "gpt-4o-mini"

    # ── Email ─────────────────────────────────────────────────────────────────
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")
    email_from: str = ""
    dry_run: bool = False
    list_repos_only: bool = False

    # ── Scheduler ─────────────────────────────────────────────────────────────
    cron_schedule: str = "0 8 * * 1"

    # ── State (PostgreSQL) ────────────────────────────────────────────────────
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5434
    postgres_user: str = ""
    postgres_password: SecretStr = SecretStr("")
    postgres_db: str = ""
    state_db_path: Path = Path("./data/state.db")
    readme_snapshot_path: Path = Path("./data/readme_snapshot.json")

    model_config = {"env_file": ".env"}
