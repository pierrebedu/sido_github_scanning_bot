"""Audit README des membres de members.yaml, un mail par membre.

Avant la boucle : PostgreSQL, API GitHub, puis un appel LLM factice.
.venv/bin/python -m sido_bot.jobs.audit
"""

import logging
import tempfile
from pathlib import Path

import httpx
import yaml

from sido_bot.config import Settings
from sido_bot.log_config import configure_logging
from sido_bot.modules.analysis.analyze import analyze_repos
from sido_bot.modules.analysis.models import ReadmeStatus, RepoAnalysis
from sido_bot.modules.github.client import Repo, list_author_repos
from sido_bot.modules.github.fetch_files import fetch_repo_files
from sido_bot.modules.github.fetch_readme import fetch_readmes_from_settings
from sido_bot.modules.llm.completion import complete_prompt
from sido_bot.modules.notification.send_mail import send_user_mail
from sido_bot.modules.readme_evaluation_creation.create import create_readme
from sido_bot.modules.readme_evaluation_creation.evaluate import evaluate_readme
from sido_bot.modules.readme_evaluation_creation.my_models import ReadmeResult
from sido_bot.modules.state.store import already_seen, check_postgres, ensure_table, mark_seen

_MEMBERS_PATH = Path(__file__).resolve().parents[2] / "config" / "members.yaml"
_GH_API = "https://api.github.com"


def load_members() -> list[tuple[str, str]]:
    """Membres avec un email. Une ligne sans email est ignorée."""
    data = yaml.safe_load(_MEMBERS_PATH.read_text(encoding="utf-8")) or {}
    members: list[tuple[str, str]] = []
    for member in data.get("members") or []:
        username = (member.get("username") or "").strip()
        email = (member.get("email") or "").strip()
        if not username:
            continue
        if not email:
            print(f"{username} : email vide, ignoré")
            continue
        members.append((username, email))
    if not members:
        raise SystemExit(f"Aucun membre avec email dans {_MEMBERS_PATH}")
    return members


def check_github(settings: Settings) -> None:
    """Un GET /user. Échoue tout de suite si le token ou l'API ne répond pas."""
    try:
        response = httpx.get(
            f"{_GH_API}/user",
            headers={
                "Authorization": f"Bearer {settings.github_token.get_secret_value()}",
                "Accept": "application/vnd.github+json",
            },
            timeout=30,
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise SystemExit(f"API GitHub injoignable : {exc}") from exc
    print(f"GitHub OK ({response.json().get('login', '?')})")


def check_llm(settings: Settings) -> None:
    """Un appel factice, une fois pour tous les membres."""
    try:
        reply = complete_prompt(settings, "Reply with the single word ok.", max_tokens=16)
    except Exception as exc:
        raise SystemExit(f"LLM injoignable : {exc}") from exc
    if not reply.strip():
        raise SystemExit("LLM : réponse vide")
    print("LLM OK")


def list_repos(settings: Settings, username: str) -> list[Repo]:
    return list_author_repos(
        token=settings.github_token.get_secret_value(),
        org=settings.github_org,
        team_slug=settings.github_team_slug,
        username=username,
    )


def classify(settings: Settings, repos: list[Repo]) -> list[RepoAnalysis]:
    return analyze_repos(fetch_readmes_from_settings(settings, repos))


def propose(settings: Settings, analysis: RepoAnalysis) -> tuple[str, ReadmeResult] | None:
    """None si le README est déjà correct. Sinon situation + proposition."""
    token = settings.github_token.get_secret_value()
    files = fetch_repo_files(token, analysis.repo_full_name)
    if analysis.readme_status in (ReadmeStatus.MISSING, ReadmeStatus.PRESENT_BUT_EMPTY):
        return "manquant", create_readme(settings, analysis, files)
    review = evaluate_readme(settings, analysis, files)
    if review.opening_describes_project_well:
        return None
    rewritten = create_readme(
        settings,
        analysis.model_copy(update={"readme_status": ReadmeStatus.PRESENT_BUT_EMPTY}),
        files,
    )
    return "incomplet", rewritten


def mail_text(proposals: list[tuple[str, ReadmeResult]]) -> tuple[str, str]:
    lines = ["Bonjour,", ""]
    for situation, result in proposals:
        if situation == "incomplet":
            reformulation = "qui pourrait être plus explicite sur le contenu du projet (le classifieur est un peu sévère, désolé!) "
        else:
            reformulation = situation
        lines.append(
            f"{result.repo_full_name} : tu as un README {reformulation}. "
            "Voici ce qu'on te propose, en pièce jointe (renomme le en .md).",
        )
        lines.append("")
    lines.append("— sido-bot")
    subject = f"sido-bot — README ({len(proposals)} dépôt(s))"
    return subject, "\n".join(lines)


def write_attachments(directory: Path, proposals: list[tuple[str, ReadmeResult]]) -> list[Path]:
    paths: list[Path] = []
    for _, result in proposals:
        path = directory / f"{result.repo_full_name.replace('/', '-')}-README.md"
        path.write_text(result.proposed_readme or "", encoding="utf-8")
        paths.append(path)
    return paths


def print_repos(settings: Settings, username: str) -> None:
    print(f"# {username}")
    repos = list_repos(settings, username)
    for repo in repos:
        print(repo.full_name)
    print(f"{len(repos)} dépôt(s)")


def audit_member(settings: Settings, username: str, email: str) -> None:
    print(f"# {username}")
    repos = list_repos(settings, username)
    pending: list[Repo] = []
    for repo in repos:
        if already_seen(settings, repo.full_name):
            print(f"{repo.full_name} : déjà dans state, README non téléchargé")
            continue
        pending.append(repo)
    analyses = classify(settings, pending)

    proposals: list[tuple[str, ReadmeResult]] = []
    for analysis in analyses:
        item = propose(settings, analysis)
        if item is None:
            print(f"{analysis.repo_full_name} : README déjà correct")
            mark_seen(
                settings,
                repo_full_name=analysis.repo_full_name,
                github_username=username,
                readme_status=analysis.readme_status.value,
                outcome="ok",
            )
            continue
        proposals.append(item)
        print(f"{item[1].repo_full_name} : README {item[0]}")

    if not proposals:
        print(f"{username} : rien à envoyer.")
        return

    subject, body = mail_text(proposals)
    with tempfile.TemporaryDirectory() as tmp:
        paths = write_attachments(Path(tmp), proposals)
        send_user_mail(settings, email, subject, body, paths)
    for situation, result in proposals:
        mark_seen(
            settings,
            repo_full_name=result.repo_full_name,
            github_username=username,
            readme_status="missing" if situation == "manquant" else "present_not_empty",
            outcome=situation,
        )
    print(f"Mail traité pour {email} ({len(proposals)} dépôt(s)).")


def main() -> None:
    configure_logging("ERROR")
    logging.getLogger("LiteLLM").setLevel(logging.ERROR)
    logging.getLogger("httpx").setLevel(logging.ERROR)

    settings = Settings()
    check_github(settings)
    members = load_members()
    print(f"{len(members)} membre(s) à traiter.")
    if settings.list_repos_only:
        print("LIST_REPOS_ONLY : aucun appel LLM")
        for username, _email in members:
            print_repos(settings, username)
        return

    check_postgres(settings)
    ensure_table(settings)
    check_llm(settings)
    for username, email in members:
        audit_member(settings, username, email)


if __name__ == "__main__":
    main()
