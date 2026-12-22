from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AssistantTurn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=5000)


class AssistantChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    messages: list[AssistantTurn] = Field(min_length=1, max_length=10)

    @model_validator(mode="after")
    def validate_conversation(self) -> "AssistantChatRequest":
        if self.messages[0].role != "user" or self.messages[-1].role != "user":
            raise ValueError("Conversation must begin and end with a visitor message.")
        if any(
            previous.role == current.role
            for previous, current in zip(self.messages, self.messages[1:])
        ):
            raise ValueError("Conversation messages must alternate visitor and assistant.")
        if sum(len(turn.content) for turn in self.messages) > 12_000:
            raise ValueError("Conversation history is too long.")
        return self


class AssistantChatResponse(BaseModel):
    reply: str = Field(min_length=1, max_length=10_000)
