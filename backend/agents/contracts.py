from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class AgentStatus(StrEnum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    OFFLINE = "offline"


class AgentDefinition(BaseModel):
    id: str
    name: str
    role: str
    description: str
    capabilities: tuple[str, ...]
    tool_names: tuple[str, ...] = ()
    timeout_seconds: int = Field(default=300, gt=0)


class AgentExecutionRequest(BaseModel):
    agent_id: str
    objective: str
    context: dict[str, object] = Field(default_factory=dict)


class AgentExecutionResult(BaseModel):
    agent_id: str
    status: Literal["completed", "failed"] = "completed"
    output: object
