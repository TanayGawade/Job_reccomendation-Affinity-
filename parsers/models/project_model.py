from pydantic import BaseModel
from typing import List, Optional

class ProjectModel(BaseModel):
    experience: int
    education_level: str
    technical_skills: List[str]
    keywords: List[str]
    soft_skills: Optional[List[str]] = []
    culture: Optional[List[str]] = []