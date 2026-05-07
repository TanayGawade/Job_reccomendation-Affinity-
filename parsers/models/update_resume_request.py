from pydantic import BaseModel

class UpdateResumeRequest(BaseModel):
    id: str