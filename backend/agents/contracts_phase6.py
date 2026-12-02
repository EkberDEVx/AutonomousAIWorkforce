from typing import Literal

from pydantic import BaseModel, Field


class AutonomousAgentDefinition(BaseModel):
    id: str
    name: str
    description: str
    role: str
    capabilities: tuple[str, ...]
    supported_tools: tuple[str, ...]
    supported_task_types: tuple[str, ...]
    model_requirements: dict[str, object]
    system_instructions: str
    timeout_seconds: int = Field(default=300, gt=0)
    max_retries: int = Field(default=2, ge=0, le=10)
    required_permissions: tuple[str, ...]
    input_schema: dict[str, object]
    output_schema: dict[str, object]
