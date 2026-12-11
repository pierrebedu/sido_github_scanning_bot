from enum import Enum

from pydantic import BaseModel


class ReadmeStatus(str, Enum):
    MISSING = "missing"
    PRESENT_BUT_EMPTY = "present_but_empty"
    PRESENT_NOT_EMPTY = "present_not_empty"


class RepoAnalysis(BaseModel):
    repo_full_name: str
    readme_status: ReadmeStatus
    readme_content: str | None
