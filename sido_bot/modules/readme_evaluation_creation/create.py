"""README absent ou vide : en proposer un à partir des fichiers du dépôt."""

import re

from sido_bot.config import Settings
from sido_bot.modules.analysis.models import RepoAnalysis
from sido_bot.modules.github.fetch_files import RepoFiles
from sido_bot.modules.llm.completion import complete_prompt
from sido_bot.modules.readme_evaluation_creation.my_models import ReadmeResult
from sido_bot.modules.readme_evaluation_creation.prompts import (
    GENERATION_SYSTEM,
    generation_user_prompt,
)

_FENCE = re.compile(r"^```(?:markdown|md)?\s*\n(.*?)```\s*$", re.DOTALL | re.IGNORECASE)


def create_readme(settings: Settings, analysis: RepoAnalysis, files: RepoFiles) -> ReadmeResult:
    raw = complete_prompt(
        settings,
        generation_user_prompt(analysis, files),
        system_prompt=GENERATION_SYSTEM,
    )
    text = raw.strip()
    fenced = _FENCE.match(text)
    return ReadmeResult(
        repo_full_name=analysis.repo_full_name,
        proposed_readme=fenced.group(1).strip() if fenced else text,
    )
