"""Mémoire « dépôt déjà traité » dans PostgreSQL. Pas le texte du README."""

from __future__ import annotations

import psycopg

from sido_bot.config import Settings

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS scanned_repos (
    repo_full_name TEXT PRIMARY KEY,
    github_username TEXT NOT NULL,
    readme_status TEXT NOT NULL,
    outcome TEXT NOT NULL,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""


def connect(settings: Settings) -> psycopg.Connection:
    if not settings.postgres_user or not settings.postgres_db:
        raise ValueError("POSTGRES_USER et POSTGRES_DB doivent être renseignés dans .env")
    return psycopg.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        user=settings.postgres_user,
        password=settings.postgres_password.get_secret_value(),
        dbname=settings.postgres_db,
        connect_timeout=10,
    )


def check_postgres(settings: Settings) -> None:
    try:
        with connect(settings) as conn:
            conn.execute("SELECT 1")
    except psycopg.Error as exc:
        raise SystemExit(f"PostgreSQL injoignable : {exc}") from exc
    print(
        f"PostgreSQL OK ({settings.postgres_host}:{settings.postgres_port}/{settings.postgres_db})"
    )


def ensure_table(settings: Settings) -> None:
    with connect(settings) as conn:
        conn.execute(_CREATE_TABLE)
        conn.commit()


def already_seen(settings: Settings, repo_full_name: str) -> bool:
    with connect(settings) as conn:
        row = conn.execute(
            "SELECT repo_full_name FROM scanned_repos WHERE repo_full_name = %s",
            (repo_full_name,),
        ).fetchone()
    return row is not None


def mark_seen(
    settings: Settings,
    *,
    repo_full_name: str,
    github_username: str,
    readme_status: str,
    outcome: str,
) -> None:
    with connect(settings) as conn:
        conn.execute(
            """
            INSERT INTO scanned_repos
                (repo_full_name, github_username, readme_status, outcome)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (repo_full_name) DO NOTHING
            """,
            (repo_full_name, github_username, readme_status, outcome),
        )
        conn.commit()
