from pydantic import BaseModel, Field
from typing import List

class FileEdit(BaseModel):
    path: str = Field(..., description="Relative path from repo root, e.g. 'math_utils.py'")
    new_content: str = Field(..., description="Complete new file content (UTF-8 text)")

class PatchPlan(BaseModel):
    edits: List[FileEdit]
    rationale: str