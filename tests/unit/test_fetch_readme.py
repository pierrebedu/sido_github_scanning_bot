from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

from sido_bot.modules.github.client import Repo
from sido_bot.modules.github.fetch_readme import fetch_readme_content, fetch_readmes


def test_fetch_readme_content_missing_returns_none() -> None:
    resp = MagicMock()
    resp.status_code = 404
    with patch("sido_bot.modules.github.fetch_readme.httpx.get", return_value=resp):
        assert fetch_readme_content("token", "org/repo") is None


def test_fetch_readmes_maps_repos() -> None:
    repos = [Repo(full_name="catie-aq/foo", pushed_at=datetime(2025, 1, 1, tzinfo=UTC))]
    with patch(
        "sido_bot.modules.github.fetch_readme.fetch_readme_content",
        return_value="# Hello",
    ):
        out = fetch_readmes("token", repos)
    assert len(out) == 1
    assert out[0].readme_content == "# Hello"
    assert out[0].full_name == "catie-aq/foo"
