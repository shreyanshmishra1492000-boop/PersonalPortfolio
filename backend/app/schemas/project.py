from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class ProjectPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    slug: str
    description: str
    status: str
    categories: list[str]
    technology_tags: list[str]
    features: list[str]
    problem: str
    solution: str
    architecture: str
    challenges: list[str]
    image_url: str | None = None
    github_url: str | None = None
    live_demo_url: str | None = None
