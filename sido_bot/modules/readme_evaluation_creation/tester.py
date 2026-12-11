"""Essai manuel : .venv/bin/python -m sido_bot.modules.readme_evaluation_creation.tester"""

import importlib.util
import logging
import sys


def _print_text_head(text: str | None, heading: str, n: int = 5) -> None:
    lines = (text or "").splitlines()[:n]
    if not lines:
        print("(vide)")
        return
    print(heading)
    for line in lines:
        print(line)


def _print_readme_head(md: str | None, n: int = 5) -> None:
    _print_text_head(md, "README généré (5 premières lignes) :", n)


def main() -> None:
    if importlib.util.find_spec("structlog") is None:
        sys.exit(
            "Lance avec : .venv/bin/python -m sido_bot.modules.readme_evaluation_creation.tester",
        )

    from sido_bot.config import Settings
    from sido_bot.log_config import configure_logging
    from sido_bot.modules.analysis.analyze import analyze_repos
    from sido_bot.modules.analysis.models import ReadmeStatus
    from sido_bot.modules.github.client import list_author_repos_from_settings
    from sido_bot.modules.github.fetch_files import fetch_repo_files
    from sido_bot.modules.github.fetch_readme import fetch_readmes_from_settings
    from sido_bot.modules.readme_evaluation_creation.create import create_readme
    from sido_bot.modules.readme_evaluation_creation.evaluate import evaluate_readme, readme_opening

    configure_logging("ERROR")
    logging.getLogger("LiteLLM").setLevel(logging.ERROR)
    logging.getLogger("httpx").setLevel(logging.ERROR)

    settings = Settings()
    token = settings.github_token.get_secret_value()
    analyses = analyze_repos(
        fetch_readmes_from_settings(settings, list_author_repos_from_settings(settings)),
    )

    for i, analysis in enumerate(analyses):
        if i:
            print("#" * 60)
        print(f"# {analysis.repo_full_name}\n{analysis.readme_status.value}")
        files = fetch_repo_files(token, analysis.repo_full_name)
        if analysis.readme_status in (ReadmeStatus.MISSING, ReadmeStatus.PRESENT_BUT_EMPTY):
            result = create_readme(settings, analysis, files)
            _print_readme_head(result.proposed_readme)
        else:
            result = evaluate_readme(settings, analysis, files)
            if result.opening_describes_project_well:
                print("repo commencant bien par une phrase de description globale du projet")
            else:
                print(
                    "repo mal décrit, ne commencant bien par une phrase de description globale du projet"
                )
                _print_text_head(
                    readme_opening(analysis.readme_content),
                    "README opening (5 premières lignes) :",
                )
                print("Relance génération (create_readme)…")
                gen = create_readme(
                    settings,
                    analysis.model_copy(
                        update={"readme_status": ReadmeStatus.PRESENT_BUT_EMPTY},
                    ),
                    files,
                )
                _print_readme_head(gen.proposed_readme)


if __name__ == "__main__":
    main()
