"""Accès GitHub : liste des repos de la team filtrés par auteur et activité récente.

Logique en deux étapes (issue du script de test) :
  1. Récupérer les repos de la team, garder ceux actifs dans la fenêtre max_age_days.
  2. Parmi ces repos, ne conserver que ceux où l'utilisateur a au moins un commit.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import httpx
import structlog

from sido_bot.config import Settings

log = structlog.get_logger(__name__)


@dataclass
class Repo:
    full_name: str  # "org/repo"
    pushed_at: datetime


_GH_API = "https://api.github.com"


def list_author_repos_from_settings(
    settings: Settings,
    max_age_days: int = 730,
) -> list[Repo]:
    """Lit token / org / team / username depuis Settings (.env)."""
    log.info(
        "github.client.list_author_repos_from_settings",
        org=settings.github_org,
        team=settings.github_team_slug,
        username=settings.github_username,
        max_age_days=max_age_days,
    )
    return list_author_repos(
        token=settings.github_token.get_secret_value(),
        org=settings.github_org,
        team_slug=settings.github_team_slug,
        username=settings.github_username,
        max_age_days=max_age_days,
    )


def list_author_repos(
    token: str,
    org: str,
    team_slug: str,
    username: str,
    max_age_days: int = 730,  # 2 ans par défaut
) -> list[Repo]:
    """Retourne les repos de la team où `username` a des commits,
    actifs dans les `max_age_days` derniers jours.
    """
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }
    cutoff = datetime.now(UTC) - timedelta(days=max_age_days)

    log.info(
        "github.client.list_author_repos",
        org=org,
        team_slug=team_slug,
        username=username,
        max_age_days=max_age_days,
        cutoff=cutoff.isoformat(),
    )
    team_repos = _fetch_team_repos(headers, org, team_slug, cutoff)
    log.info("github.client.team_repos_fetched", active_count=len(team_repos))
    repos = _filter_by_author(headers, org, username, team_repos)
    log.info(
        "github.client.list_author_repos_done",
        repo_count=len(repos),
        repos=[r.full_name for r in repos],
    )
    return repos


# ── Étape 1 ───────────────────────────────────────────────────────────────────


def _fetch_team_repos(
    headers: dict[str, str],
    org: str,
    team_slug: str,
    cutoff: datetime,
) -> dict[str, datetime]:
    """Retourne {full_name: pushed_at} pour les repos de la team
    dont le dernier push est postérieur à `cutoff`.
    """
    result: dict[str, datetime] = {}
    page = 1

    while True:
        log.debug("github.client.api_team_repos", org=org, team_slug=team_slug, page=page)
        resp = httpx.get(
            f"{_GH_API}/orgs/{org}/teams/{team_slug}/repos",
            headers=headers,
            params={"per_page": 100, "page": page},
        )
        resp.raise_for_status()
        batch = resp.json()
        if not batch:
            break
        log.debug("github.client.api_team_repos_page", page=page, batch_size=len(batch))

        for repo in batch:
            pushed_at = datetime.fromisoformat(repo["pushed_at"].replace("Z", "+00:00"))
            if pushed_at >= cutoff:
                result[repo["full_name"]] = pushed_at

        page += 1

    return result


# ── Étape 2 ───────────────────────────────────────────────────────────────────


def _filter_by_author(
    headers: dict[str, str],
    org: str,
    username: str,
    team_repos: dict[str, datetime],
) -> list[Repo]:
    """Parmi `team_repos`, ceux où `username` a au moins un commit (un appel par dépôt)."""
    found: list[str] = []
    for full_name in team_repos:
        owner, repo = full_name.split("/", 1)
        log.debug("github.client.api_commits", org=org, repo=full_name, author=username)
        resp = httpx.get(
            f"{_GH_API}/repos/{owner}/{repo}/commits",
            headers=headers,
            params={"author": username, "per_page": 1},
        )
        if resp.status_code in (404, 409):
            continue
        resp.raise_for_status()
        if resp.json():
            found.append(full_name)
    return sorted(
        [Repo(full_name=fn, pushed_at=team_repos[fn]) for fn in found],
        key=lambda r: r.full_name,
    )


if __name__ == "__main__":
    # Aide-mémoire perso : lancer depuis la racine du repo avec le venv activé :
    #   python -m sido_bot.modules.github.client
    #
    # Chaîne d'appels :
    #   .env  →  config.Settings()  lit GITHUB_*
    #   →  list_author_repos_from_settings(settings)
    #   →  list_author_repos(...)
    #   →  _fetch_team_repos()  puis  _filter_by_author()
    from sido_bot.config import Settings
    from sido_bot.log_config import configure_logging

    configure_logging()
    settings = Settings()  # remplit via le .env et la variable env_file.
    repos = list_author_repos_from_settings(settings)
    for repo in repos:
        print(f"{repo.full_name}  ({repo.pushed_at.date()})")
    print(f"\n{len(repos)} repos")
