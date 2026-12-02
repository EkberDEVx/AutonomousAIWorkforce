from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class RiskLevel(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class Permission(StrEnum):
    FILE_READ = "filesystem.read"
    FILE_WRITE = "filesystem.write"
    FILE_DELETE = "filesystem.delete"
    TERMINAL_EXECUTE = "terminal.execute"
    GIT_READ = "git.read"
    GIT_WRITE = "git.write"
    BROWSER_NAVIGATE = "browser.navigate"
    DOCUMENT_WRITE = "document.write"


class ToolDefinition(BaseModel):
    id: str
    name: str
    description: str
    version: str = "1.0.0"
    input_schema: dict[str, object]
    output_schema: dict[str, object]
    required_permissions: tuple[Permission, ...]
    environment: Literal["host-trusted", "docker", "browser"]
    timeout_seconds: int = Field(default=30, gt=0)
    cpu_limit: str = "1"
    memory_limit: str = "512m"
    risk_level: RiskLevel


class ToolInvocation(BaseModel):
    id: str
    task_id: str | None = None
    agent_id: str
    tool_id: str
    status: Literal["QUEUED", "RUNNING", "SUCCEEDED", "FAILED", "CANCELLED"]
    input: dict[str, object]
    output: dict[str, object] | None = None
    error: str | None = None
    environment: str
    started_at: str
    ended_at: str | None = None
    duration_ms: int | None = None


class ToolExecutionRequest(BaseModel):
    task_id: str | None = None
    agent_id: str = "master"
    tool_id: str
    input: dict[str, object] = Field(default_factory=dict)
    idempotency_key: str | None = None
