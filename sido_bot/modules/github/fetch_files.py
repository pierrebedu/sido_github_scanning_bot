"""Fichiers utiles d'un dépôt, pour rédiger ou vérifier un README.

On ne télécharge pas tout le repo : arbre GitHub, puis une poignée de
manifestes et de sources, avec un plafond de taille.
"""

from __future__ import annotations

from dataclasses import dataclass

import httpx
import structlog

from sido_bot.config import Settings
from sido_bot.modules.github.client import Repo

log = structlog.get_logger(__name__)

_GH_API = "https://api.github.com"
_MAX_FILES = 8
_MAX_FILE_CHARS = 6_000
_MAX_TOTAL_CHARS = 30_000

_SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "vendor",
    "target",
    "__pycache__",
}
_SKIP_SUFFIXES = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".ico",
    ".svg",
    ".pdf",
    ".zip",
    ".whl",
    ".lock",
}
_MANIFESTS = {
    "pyproject.toml",
    "setup.py",
    "requirements.txt",
    "package.json",
    "cargo.toml",
    "go.mod",
    "dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    "makefile",
}
_SOURCE_SUFFIXES = {".py", ".ts", ".tsx", ".js", ".go", ".rs", ".java"}


@dataclass
class RepoFile:
    path: str
    content: str


@dataclass
class RepoFiles:
    """Fichiers choisis d'un dépôt, passés à create_readme ou evaluate_readme."""

    full_name: str
    files: list[RepoFile]


def fetch_repo_files_from_settings(settings: Settings, repo: Repo) -> RepoFiles:
    return fetch_repo_files(settings.github_token.get_secret_value(), repo.full_name)


def fetch_repo_files(token: str, full_name: str) -> RepoFiles:
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    owner, name = full_name.split("/", 1)
    branch = _default_branch(headers, owner, name)
    paths = _pick_paths(_tree_paths(headers, owner, name, branch))
    files: list[RepoFile] = []
    total = 0
    for path in paths:
        if len(files) >= _MAX_FILES or total >= _MAX_TOTAL_CHARS:
            break
        text = _file_text(headers, owner, name, path, branch)
        if not text:
            continue
        text = text[:_MAX_FILE_CHARS]
        files.append(RepoFile(path=path, content=text))
        total += len(text)
    log.info("github.fetch_repo_files", full_name=full_name, file_count=len(files), chars=total)
    return RepoFiles(full_name=full_name, files=files)


def _default_branch(headers: dict[str, str], owner: str, name: str) -> str:
    resp = httpx.get(f"{_GH_API}/repos/{owner}/{name}", headers=headers)
    resp.raise_for_status()
    branch = resp.json()["default_branch"]
    return str(branch)


def _tree_paths(headers: dict[str, str], owner: str, name: str, branch: str) -> list[str]:
    resp = httpx.get(
        f"{_GH_API}/repos/{owner}/{name}/git/trees/{branch}",
        headers=headers,
        params={"recursive": "1"},
    )
    resp.raise_for_status()
    paths: list[str] = []
    for item in resp.json().get("tree", []):
        if item.get("type") != "blob":
            continue
        path = item["path"]
        if _skipped(path):
            continue
        paths.append(path)
    return paths


def _skipped(path: str) -> bool:
    parts = path.split("/")
    if any(part in _SKIP_DIRS for part in parts[:-1]):
        return True
    lower = path.lower()
    if lower.endswith(tuple(_SKIP_SUFFIXES)):
        return True
    name = parts[-1].lower()
    return name.startswith("readme")


def _pick_paths(paths: list[str]) -> list[str]:
    manifests = [p for p in paths if p.split("/")[-1].lower() in _MANIFESTS]
    sources = [
        p for p in paths if p not in manifests and p.lower().endswith(tuple(_SOURCE_SUFFIXES))
    ]
    manifests.sort(key=lambda p: (p.count("/"), p))
    sources.sort(key=lambda p: (p.count("/"), p))
    return manifests + sources


def _file_text(
    headers: dict[str, str], owner: str, name: str, path: str, branch: str
) -> str | None:
    resp = httpx.get(
        f"{_GH_API}/repos/{owner}/{name}/contents/{path}",
        headers={**headers, "Accept": "application/vnd.github.raw"},
        params={"ref": branch},
    )
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    return resp.text.strip() or None
