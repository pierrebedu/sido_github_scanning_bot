from sido_bot.modules.analysis.models import ReadmeStatus, RepoAnalysis
from sido_bot.modules.github.fetch_files import RepoFiles

GENERATION_SYSTEM = "Réponds uniquement avec le markdown du README."
REVIEW_SYSTEM = (
    "You classify whether a README opening describes the project. "
    "Reply with exactly one word: True or False. No explanation, no punctuation.\n"
    "True: the opening contains at least one sentence that says, even roughly and with "
    "imperfect grammar, what the project is or what it does. A markdown title, badges, "
    "or a blank line before that sentence still counts as True. A short or incomplete "
    "description is True.\n"
    "False: there is no such sentence — only a title, badges, a license, install commands, "
    "a changelog, or code.\n"
    "Do not answer False because details from the repository files are missing. "
    "A real attempt at a project sentence is True."
)


def _files(files: RepoFiles) -> str:
    if not files.files:
        return "(aucun fichier de dépôt)"
    return "\n\n".join(f"### {f.path}\n{f.content}" for f in files.files)


def generation_user_prompt(analysis: RepoAnalysis, files: RepoFiles) -> str:
    situation = "absent" if analysis.readme_status is ReadmeStatus.MISSING else "vide"
    return (
        f"Dépôt : {analysis.repo_full_name}\nREADME {situation}.\n"
        f"Rédige un README markdown en français à partir de ces fichiers.\n\n{_files(files)}"
    )


def review_user_prompt(full_name: str, opening: str, files: RepoFiles) -> str:
    # Les chemins suffisent : coller le source pousse le modèle à exiger un README complet.
    paths = ", ".join(f.path for f in files.files[:12]) or "(none)"
    return (
        f"Repository: {full_name}\n"
        f"File paths (context only, the opening does not have to mention them): {paths}\n\n"
        f"README opening:\n{opening or '(empty)'}\n\n"
        "Does this opening contain a sentence that roughly describes what the project is or what it does?\n"
        "A title before that sentence is fine. Answer True if that sentence exists, even if it is short.\n"
        "Answer with a single word: True or False."
    )
