from datetime import datetime
from typing import Annotated
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.models.contact_message import ContactMessage
from app.models.project import Project
from app.models.skill import Skill


DisplayOrder = Annotated[int, Field(ge=0, le=100_000)]


def _validate_image_url(value: str | None) -> str | None:
    if value is None:
        return None
    if value.startswith("/") and not value.startswith("//") and "\\" not in value:
        return value
    parsed = urlsplit(value)
    if parsed.scheme == "https" and parsed.netloc and not parsed.username and not parsed.password:
        return value
    raise ValueError("Image URL must be a site-relative path or an HTTPS URL.")


def _validate_external_url(value: str | None) -> str | None:
    if value is None:
        return None
    parsed = urlsplit(value)
    if parsed.scheme == "https" and parsed.netloc and not parsed.username and not parsed.password:
        return value
    raise ValueError("External project links must be HTTPS URLs.")


class AdminLogin(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class AdminSessionRead(BaseModel):
    email: EmailStr
    csrf_token: str


class ProjectAdminFields(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)
    slug: str = Field(
        min_length=1,
        max_length=120,
        pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
    )
    description: str = Field(min_length=1, max_length=2000)
    status: str = Field(min_length=1, max_length=80)
    categories: list[str] = Field(min_length=1, max_length=12)
    technology_tags: list[str] = Field(min_length=1, max_length=30)
    features: list[str] = Field(min_length=1, max_length=30)
    problem: str = Field(min_length=1, max_length=5000)
    solution: str = Field(min_length=1, max_length=5000)
    architecture: str = Field(min_length=1, max_length=5000)
    challenges: list[str] = Field(min_length=1, max_length=30)
    image_url: str | None = Field(default=None, max_length=500)
    github_url: str | None = Field(default=None, max_length=500)
    live_demo_url: str | None = Field(default=None, max_length=500)
    display_order: DisplayOrder = 0

    @field_validator("categories", "technology_tags", "features", "challenges")
    @classmethod
    def validate_text_lists(cls, values: list[str]) -> list[str]:
        if any(not value for value in values):
            raise ValueError("List values cannot be blank.")
        if len({value.casefold() for value in values}) != len(values):
            raise ValueError("List values must be unique.")
        return values

    @field_validator("image_url")
    @classmethod
    def validate_image_url(cls, value: str | None) -> str | None:
        return _validate_image_url(value)

    @field_validator("github_url", "live_demo_url")
    @classmethod
    def validate_external_urls(cls, value: str | None) -> str | None:
        return _validate_external_url(value)


class ProjectAdminCreate(ProjectAdminFields):
    is_published: bool = False


class ProjectAdminUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=120)
    slug: str | None = Field(
        default=None,
        min_length=1,
        max_length=120,
        pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
    )
    description: str | None = Field(default=None, min_length=1, max_length=2000)
    status: str | None = Field(default=None, min_length=1, max_length=80)
    categories: list[str] | None = Field(default=None, min_length=1, max_length=12)
    technology_tags: list[str] | None = Field(default=None, min_length=1, max_length=30)
    features: list[str] | None = Field(default=None, min_length=1, max_length=30)
    problem: str | None = Field(default=None, min_length=1, max_length=5000)
    solution: str | None = Field(default=None, min_length=1, max_length=5000)
    architecture: str | None = Field(default=None, min_length=1, max_length=5000)
    challenges: list[str] | None = Field(default=None, min_length=1, max_length=30)
    image_url: str | None = Field(default=None, max_length=500)
    github_url: str | None = Field(default=None, max_length=500)
    live_demo_url: str | None = Field(default=None, max_length=500)
    is_published: bool | None = None
    display_order: DisplayOrder | None = None

    @model_validator(mode="after")
    def validate_update_payload(self) -> "ProjectAdminUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one project field is required.")
        nullable_fields = {"image_url", "github_url", "live_demo_url"}
        if any(
            getattr(self, field_name) is None and field_name not in nullable_fields
            for field_name in self.model_fields_set
        ):
            raise ValueError("Only project URL fields may be set to null.")
        return self

    @field_validator("categories", "technology_tags", "features", "challenges")
    @classmethod
    def validate_text_lists(cls, values: list[str] | None) -> list[str] | None:
        if values is None:
            return values
        if any(not value for value in values):
            raise ValueError("List values cannot be blank.")
        if len({value.casefold() for value in values}) != len(values):
            raise ValueError("List values must be unique.")
        return values

    @field_validator("image_url")
    @classmethod
    def validate_image_url(cls, value: str | None) -> str | None:
        return _validate_image_url(value)

    @field_validator("github_url", "live_demo_url")
    @classmethod
    def validate_external_urls(cls, value: str | None) -> str | None:
        return _validate_external_url(value)


class ProjectAdminRead(ProjectAdminFields):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int
    is_published: bool
    created_at: datetime
    updated_at: datetime

class SkillAdminCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=1, max_length=1000)
    display_order: DisplayOrder = 0
    is_published: bool = False


class SkillAdminUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=120)
    category: str | None = Field(default=None, min_length=1, max_length=80)
    description: str | None = Field(default=None, min_length=1, max_length=1000)
    display_order: DisplayOrder | None = None
    is_published: bool | None = None

    @model_validator(mode="after")
    def validate_update_payload(self) -> "SkillAdminUpdate":
        if not self.model_fields_set or any(
            getattr(self, field_name) is None for field_name in self.model_fields_set
        ):
            raise ValueError("Provide at least one non-null skill field.")
        return self


class SkillAdminRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str
    description: str
    is_published: bool
    display_order: int
    created_at: datetime
    updated_at: datetime


class ContactMessageAdminRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    subject: str
    message: str
    is_read: bool
    created_at: datetime


class ContactMessageUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_read: bool


class AdminDashboardStats(BaseModel):
    total_projects: int
    published_projects: int
    total_skills: int
    published_skills: int
    total_messages: int
    unread_messages: int


def project_admin_read(project: Project) -> ProjectAdminRead:
    return ProjectAdminRead.model_validate(project)


def skill_admin_read(skill: Skill) -> SkillAdminRead:
    return SkillAdminRead.model_validate(skill)


def contact_message_admin_read(message: ContactMessage) -> ContactMessageAdminRead:
    return ContactMessageAdminRead.model_validate(message)
