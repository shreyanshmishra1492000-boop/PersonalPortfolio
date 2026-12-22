from pydantic import BaseModel, ConfigDict


class SkillPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    category: str
    description: str
