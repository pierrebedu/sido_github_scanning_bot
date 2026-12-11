from pydantic import BaseModel


class ReadmeResult(BaseModel):
    repo_full_name: str
    proposed_readme: str | None = None
    opening_describes_project_well: bool | None = None
