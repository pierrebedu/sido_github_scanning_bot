"""Classification README sans LLM ni I/O réseau."""

from __future__ import annotations

import structlog

from sido_bot.modules.analysis.models import ReadmeStatus, RepoAnalysis
from sido_bot.modules.github.fetch_readme import RepoReadme

log = structlog.get_logger(__name__)


def analyze_repo(item: RepoReadme) -> RepoAnalysis:
    log.debug("analysis.analyze_repo", full_name=item.full_name)
    content = item.readme_content

    if content is None:
        analysis = _result(item, ReadmeStatus.MISSING, None)
        _log_analysis(item.full_name, analysis)
        return analysis

    if not content.strip():
        analysis = _result(item, ReadmeStatus.PRESENT_BUT_EMPTY, content)
        _log_analysis(item.full_name, analysis)
        return analysis

    analysis = _result(item, ReadmeStatus.PRESENT_NOT_EMPTY, content)
    _log_analysis(item.full_name, analysis)
    return analysis


def analyze_repos(items: list[RepoReadme]) -> list[RepoAnalysis]:
    log.info("analysis.analyze_repos.start", repo_count=len(items))
    results = [analyze_repo(item) for item in items]
    by_status: dict[str, int] = {}
    for r in results:
        by_status[r.readme_status.value] = by_status.get(r.readme_status.value, 0) + 1
    log.info(
        "analysis.analyze_repos.done",
        repo_count=len(results),
        by_status=by_status,
    )
    return results


def _log_analysis(full_name: str, analysis: RepoAnalysis) -> None:
    log.info(
        "analysis.analyze_repo.done",
        full_name=full_name,
        status=analysis.readme_status.value,
    )


def _result(
    item: RepoReadme,
    status: ReadmeStatus,
    content: str | None,
) -> RepoAnalysis:
    return RepoAnalysis(
        repo_full_name=item.full_name,
        readme_status=status,
        readme_content=content,
    )


if __name__ == "__main__":
    #   python -m sido_bot.modules.analysis.analyze
    from sido_bot.config import Settings
    from sido_bot.log_config import configure_logging
    from sido_bot.modules.github.client import list_author_repos_from_settings
    from sido_bot.modules.github.fetch_readme import fetch_readmes_from_settings

    configure_logging()
    settings = Settings()
    repos = list_author_repos_from_settings(settings)
    with_readme = fetch_readmes_from_settings(settings, repos)
    analyses = analyze_repos(with_readme)

    for a in analyses:
        if a.readme_status in (ReadmeStatus.MISSING, ReadmeStatus.PRESENT_BUT_EMPTY):
            action = "génération"
        else:
            action = "revue LLM"
        print(f"{a.repo_full_name}  [{a.readme_status.value}]  → {action}")
    print(f"\n{len(analyses)} repos analysés")
