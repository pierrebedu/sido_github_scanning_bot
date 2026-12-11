from datetime import UTC, datetime

from sido_bot.modules.analysis.analyze import analyze_repo
from sido_bot.modules.analysis.models import ReadmeStatus
from sido_bot.modules.github.fetch_readme import RepoReadme


def _item(content: str | None) -> RepoReadme:
    return RepoReadme(
        full_name="catie-aq/demo",
        pushed_at=datetime(2025, 6, 1, tzinfo=UTC),
        readme_content=content,
    )


def test_missing_readme() -> None:
    out = analyze_repo(_item(None))
    assert out.readme_status is ReadmeStatus.MISSING


def test_present_but_empty() -> None:
    out = analyze_repo(_item("   \n"))
    assert out.readme_status is ReadmeStatus.PRESENT_BUT_EMPTY


def test_present_not_empty() -> None:
    out = analyze_repo(_item("# Title\n\nSome content."))
    assert out.readme_status is ReadmeStatus.PRESENT_NOT_EMPTY
