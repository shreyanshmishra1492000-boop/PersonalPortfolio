from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ContactCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=2, max_length=80)
    email: EmailStr = Field(max_length=254)
    subject: str = Field(min_length=3, max_length=120)
    message: str = Field(min_length=10, max_length=2000)


class ContactCreated(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    detail: str = "Your message has been received."
