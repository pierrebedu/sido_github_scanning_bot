"""Tests unitaires du client GitHub (httpx mocké, pas de réseau)."""
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

from sido_bot.modules.github.client import list_author_repos


def _response(json_data: object) -> MagicMock:
    resp = MagicMock()
    resp.raise_for_status = MagicMock()
    resp.json.return_value = json_data
    return resp


def _mock_httpx_get(url: str, *, params: dict | None = None, **_kwargs: object) -> MagicMock:
    now = datetime.now(timezone.utc)
    recent = (now - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    stale = (now - timedelta(days=900)).strftime("%Y-%m-%dT%H:%M:%SZ")
    page = (params or {}).get("page", 1)

    if "search/commits" in url:
        if page > 1:
            return _response({"items": []})
        return _response(
            {
                "items": [
                    {"repository": {"full_name": "catie-aq/active"}},
                    {"repository": {"full_name": "catie-aq/outside-team"}},
                ],
            }
        )
    if "/teams/" in url:
        if page > 1:
            return _response([])
        return _response(
            [
                {"full_name": "catie-aq/active", "pushed_at": recent},
                {"full_name": "catie-aq/stale", "pushed_at": stale},
                {"full_name": "catie-aq/no-commits", "pushed_at": recent},
            ]
        )
    raise AssertionError(f"URL inattendue: {url}")


@patch("sido_bot.modules.github.client.httpx.get", side_effect=_mock_httpx_get)
def test_list_author_repos_filters_by_age_and_author(_mock_get: MagicMock) -> None:
    repos = list_author_repos(
        token="test-token",
        org="catie-aq",
        team_slug="sido-all",
        username="alice",
        max_age_days=730,
    )

    assert len(repos) == 1
    assert repos[0].full_name == "catie-aq/active"
    assert repos[0].pushed_at.tzinfo is not None
