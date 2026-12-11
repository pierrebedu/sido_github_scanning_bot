"""README présent : l'ouverture est-elle cohérente avec les fichiers du dépôt ?"""

import re

from sido_bot.config import Settings
from sido_bot.modules.analysis.models import ReadmeStatus, RepoAnalysis
from sido_bot.modules.github.fetch_files import RepoFiles
from sido_bot.modules.llm.completion import complete_prompt
from sido_bot.modules.readme_evaluation_creation.my_models import ReadmeResult
from sido_bot.modules.readme_evaluation_creation.prompts import REVIEW_SYSTEM, review_user_prompt


_MAX_OPENING_WORDS = 500


def readme_opening(readme_content: str | None) -> str:
    """Les 500 premiers mots du README, mise en forme d'origine conservée."""
    text = (readme_content or "").strip()
    end = len(text)
    for count, match in enumerate(re.finditer(r"\S+", text), start=1):
        if count == _MAX_OPENING_WORDS:
            end = match.end()
            break
    return text[:end].strip()


def evaluate_readme(settings: Settings, analysis: RepoAnalysis, files: RepoFiles) -> ReadmeResult:
    if analysis.readme_status is not ReadmeStatus.PRESENT_NOT_EMPTY:
        raise ValueError(f"statut inattendu : {analysis.readme_status.value}")
    opening = readme_opening(analysis.readme_content)
    raw = complete_prompt(
        settings,
        review_user_prompt(analysis.repo_full_name, opening, files),
        system_prompt=REVIEW_SYSTEM,
        temperature=0,
        max_tokens=16,
    )
    token = raw.strip().split()[0].lower().rstrip(".,;") if raw.strip() else ""
    if token not in ("true", "false"):
        raise ValueError("Réponse LLM invalide (True ou False attendu)")
    return ReadmeResult(
        repo_full_name=analysis.repo_full_name,
        opening_describes_project_well=token == "true",
    )
