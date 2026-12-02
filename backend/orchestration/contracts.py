from datetime import datetime, timezone
from enum import StrEnum
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class TaskStatus(StrEnum):
    PENDING = "PENDING"
    PLANNED = "PLANNED"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    WAITING = "WAITING"
    VERIFYING = "VERIFYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    PAUSED = "PAUSED"


class SubtaskStatus(StrEnum):
    PENDING = "PENDING"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    WAITING = "WAITING"
    VERIFYING = "VERIFYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    PAUSED = "PAUSED"


class ObjectiveInput(BaseModel):
    objective: str = Field(min_length=3, max_length=20_000)
    priority: Literal["low", "normal", "high"] = "normal"
    deadline: datetime | None = None
    budget: dict[str, float] = Field(default_factory=dict)


class Subtask(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    parent_task_id: str | None = None
    title: str | None = None
    objective: str
    description: str
    required_capabilities: tuple[str, ...]
    required_tools: tuple[str, ...] = ()
    expected_output: dict[str, object] = Field(default_factory=dict)
    execution_strategy: Literal["sequential", "parallel"] = "sequential"
    verification_criteria: tuple[str, ...] = ()
    assigned_agent: str | None = None
    selected_model: str | None = None
    dependencies: tuple[str, ...] = ()
    priority: Literal["low", "normal", "high"] = "normal"
    status: SubtaskStatus = SubtaskStatus.PENDING
    retry_count: int = 0
    max_retries: int = 2
    retry_policy: dict[str, object] = Field(default_factory=lambda: {"strategy": "exponential_backoff", "max_retries": 2})
    timeout_seconds: int = Field(default=300, gt=0)
    output: dict[str, object] | None = None
    error: str | None = None


class ExecutionPlan(BaseModel):
    subtasks: list[Subtask]
    estimated_complexity: Literal["low", "medium", "high"]
    rationale: str


class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    objective: str
    priority: Literal["low", "normal", "high"] = "normal"
    deadline: datetime | None = None
    budget: dict[str, float] = Field(default_factory=dict)
    status: TaskStatus = TaskStatus.PLANNED
    plan: ExecutionPlan
    final_result: dict[str, object] | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ExecutionEvent(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    task_id: str
    subtask_id: str | None = None
    event_type: str
    message: str
    details: dict[str, object] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
