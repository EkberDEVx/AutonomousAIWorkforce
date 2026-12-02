from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class ModelCapability(StrEnum):
    TEXT = "text"
    REASONING = "reasoning"
    VISION = "vision"
    TOOL_CALLING = "tool_calling"
    STRUCTURED_OUTPUT = "structured_output"
    LONG_CONTEXT = "long_context"
    EMBEDDINGS = "embeddings"


class ProviderStatus(StrEnum):
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"
    NOT_CONFIGURED = "not_configured"


class ProviderConfig(BaseModel):
    id: str
    name: str
    base_url: str | None = None
    requires_api_key: bool = True


class ModelConfig(BaseModel):
    id: str
    provider_id: str
    display_name: str
    capabilities: tuple[ModelCapability, ...] = ()
    context_window: int | None = Field(default=None, gt=0)


class CompletionRequest(BaseModel):
    model_id: str
    messages: list[dict[str, str]]
    temperature: float = Field(default=0.2, ge=0, le=2)


class CompletionResult(BaseModel):
    provider_id: str
    model_id: str
    content: str
    finish_reason: Literal["stop", "length", "error"]
