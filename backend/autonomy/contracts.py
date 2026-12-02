from datetime import datetime, timezone
from enum import StrEnum
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class MasterState(StrEnum):
    ANALYZING = "ANALYZING"
    PLANNING = "PLANNING"
    PLAN_REVIEW = "PLAN_REVIEW"
    EXECUTING = "EXECUTING"
    MONITORING = "MONITORING"
    REPLANNING = "REPLANNING"
    VERIFYING = "VERIFYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    WAITING_FOR_APPROVAL = "WAITING_FOR_APPROVAL"
    CANCELLED = "CANCELLED"


class VerificationStatus(StrEnum):
    SUCCESS = "SUCCESS"
    PARTIAL_SUCCESS = "PARTIAL_SUCCESS"
    FAILED = "FAILED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    BLOCKED = "BLOCKED"


class MasterLimits(BaseModel):
    max_planning_iterations: int = Field(default=3, ge=1, le=20)
    max_replanning_iterations: int = Field(default=3, ge=1, le=20)
    max_delegation_depth: int = Field(default=3, ge=1, le=10)
    max_concurrent_agents: int = Field(default=4, ge=1, le=32)
    max_task_retries: int = Field(default=3, ge=0, le=20)
    max_execution_seconds: int = Field(default=3600, ge=1, le=86_400)


class AgentMessage(BaseModel):
    message_id: str = Field(default_factory=lambda: str(uuid4()))
    conversation_id: str
    task_id: str | None = None
    sender_agent: str
    recipient_agent: str
    message_type: Literal["TASK_ASSIGNMENT", "TASK_ACCEPTED", "TASK_PROGRESS", "TASK_RESULT", "TASK_FAILED", "CLARIFICATION_REQUEST", "BLOCKER_REPORT", "REVIEW_REQUEST", "REVIEW_RESULT", "HANDOFF", "CANCELLATION"]
    payload: dict[str, object] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    correlation_id: str


class ApprovalRequest(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    task_id: str
    operation: str
    description: str
    requested_permissions: tuple[str, ...]
    status: Literal["PENDING", "APPROVED", "REJECTED", "EXPIRED", "CANCELLED"] = "PENDING"
    requested_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime
    resolved_at: datetime | None = None


class MemoryRecord(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    project_id: str
    task_id: str | None = None
    category: Literal["TASK_CONTEXT", "PROJECT_CONTEXT", "AGENT_WORKING_CONTEXT", "EXECUTION_HISTORY", "USER_PREFERENCES"]
    content: dict[str, object]
    provenance: str
    verified: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime | None = None
