"""2ᵉ passe GitHub : README des repos déjà filtrés par client.list_author_repos."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import structlog

from sido_bot.config import Settings

log = structlog.get_logger(__name__)
from sido_bot.modules.github.client import Repo

_GH_API = "https://api.github.com"


@dataclass
class RepoReadme:
    """Entrée pour analysis/ : métadonnées repo + contenu README ou absence."""

    full_name: str
    pushed_at: datetime
    readme_content: str | None


def _bearer_headers(token: str, *, accept: str = "application/vnd.github+json") -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", "Accept": accept}


def fetch_readme_content(token: str, full_name: str) -> str | None:
    """GET /repos/{owner}/{repo}/readme — None si pas de README (404)."""
    owner, repo = full_name.split("/", 1)
    url = f"{_GH_API}/repos/{owner}/{repo}/readme"
    log.debug("github.fetch_readme.api_readme", full_name=full_name)
    resp = httpx.get(url, headers=_bearer_headers(token, accept="application/vnd.github.raw"))
    if resp.status_code == 404:
        log.info("github.fetch_readme.missing", full_name=full_name)
        return None
    resp.raise_for_status()
    text = resp.text
    content = text if text.strip() else None
    log.info(
        "github.fetch_readme.fetched",
        full_name=full_name,
        has_content=content is not None,
        char_count=len(content) if content else 0,
    )
    return content


def fetch_readmes(token: str, repos: list[Repo]) -> list[RepoReadme]:
    """Un appel API par repo filtré ; pas de re-liste team/commits."""
    log.info("github.fetch_readmes.start", repo_count=len(repos))
    items = [
        RepoReadme(
            full_name=repo.full_name,
            pushed_at=repo.pushed_at,
            readme_content=fetch_readme_content(token, repo.full_name),
        )
        for repo in repos
    ]
    with_content = sum(1 for i in items if i.readme_content)
    log.info(
        "github.fetch_readmes.done",
        repo_count=len(items),
        with_readme=with_content,
        without_readme=len(items) - with_content,
    )
    return items


def fetch_readmes_from_settings(settings: Settings, repos: list[Repo]) -> list[RepoReadme]:
    log.info("github.fetch_readmes_from_settings", repo_count=len(repos))
    return fetch_readmes(settings.github_token.get_secret_value(), repos)


def save_readme_snapshot(path: Path, items: list[RepoReadme]) -> None:
    """Snapshot JSON pour debug / reprise ; analysis/ peut recevoir list[RepoReadme] en mémoire."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload: dict[str, Any] = {
        "fetched_at": datetime.now(UTC).isoformat(),
        "repos": [_repo_readme_to_json_item(item) for item in items],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("github.save_readme_snapshot", path=str(path), repo_count=len(items))


def load_readme_snapshot(path: Path) -> list[RepoReadme]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [_repo_readme_from_json_item(row) for row in data["repos"]]


def _repo_readme_to_json_item(item: RepoReadme) -> dict[str, Any]:
    row = asdict(item)
    row["pushed_at"] = item.pushed_at.isoformat()
    return row


def _repo_readme_from_json_item(row: dict[str, Any]) -> RepoReadme:
    pushed = datetime.fromisoformat(row["pushed_at"].replace("Z", "+00:00"))
    return RepoReadme(
        full_name=row["full_name"],
        pushed_at=pushed,
        readme_content=row["readme_content"],
    )


if __name__ == "__main__":
    #   python -m sido_bot.modules.github.fetch_readme
    #
    #   client (liste) → fetch_readmes → save_readme_snapshot
    from sido_bot.config import Settings
    from sido_bot.log_config import configure_logging
    from sido_bot.modules.github.client import list_author_repos_from_settings

    configure_logging()
    settings = Settings()
    repos = list_author_repos_from_settings(settings)
    with_readme = fetch_readmes_from_settings(settings, repos)
    save_readme_snapshot(settings.readme_snapshot_path, with_readme)

    for row in with_readme:
        status = "README" if row.readme_content else "pas de README"
        print(f"{row.full_name}  ({status})")
    print(f"\n{len(with_readme)} repos → {settings.readme_snapshot_path}")
