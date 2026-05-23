"""Task data model."""

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


def _utc_now() -> datetime:
    """Get current UTC time with timezone info."""
    return datetime.now(timezone.utc)


class TaskType(str, Enum):
    """Task type enum."""

    SCHEDULED = "scheduled"
    ASYNC = "async"
    UNKNOWN = "unknown"  # For backward compatibility with old data


class TaskStatus(str, Enum):
    """Task status enum."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class Task(BaseModel):
    """Task model."""

    id: str
    name: str
    description: str | None = None
    task_type: TaskType
    schedule: str | None = None  # cron expression for scheduled tasks
    command: str  # command or script to execute
    status: TaskStatus = TaskStatus.PENDING
    enabled: bool = True  # whether the task is enabled to run
    created_at: datetime = Field(default_factory=_utc_now)
    updated_at: datetime = Field(default_factory=_utc_now)
    last_run_at: datetime | None = None
    next_run_at: datetime | None = None
    retry_count: int = 0
    max_retries: int = 3
    metadata: dict[str, Any] = Field(default_factory=dict)


class TaskCreate(BaseModel):
    """Task creation request model."""

    name: str
    description: str | None = None
    task_type: TaskType
    schedule: str | None = None
    command: str
    max_retries: int = 3
    enabled: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)


class TaskUpdate(BaseModel):
    """Task update request model."""

    name: str | None = None
    description: str | None = None
    schedule: str | None = None
    command: str | None = None
    max_retries: int | None = None
    enabled: bool | None = None
    metadata: dict[str, Any] | None = None


class TaskResponse(BaseModel):
    """Task response model."""

    id: str
    name: str
    description: str | None
    task_type: TaskType
    schedule: str | None
    command: str
    status: TaskStatus
    enabled: bool
    created_at: datetime
    updated_at: datetime
    last_run_at: datetime | None
    next_run_at: datetime | None
    retry_count: int
    max_retries: int
    metadata: dict[str, Any]


class RawTaskData(BaseModel):
    """Raw task data for unknown/invalid task types."""

    id: str
    name: str
    description: str | None = None
    task_type: str  # Original string value
    schedule: str | None = None
    command: str
    status: str
    created_at: datetime
    updated_at: datetime
    last_run_at: datetime | None = None
    next_run_at: datetime | None = None
    retry_count: int = 0
    max_retries: int = 3
    metadata: dict[str, Any] = Field(default_factory=dict)
    is_valid: bool = False  # Indicates this is an invalid task
    error: str | None = None  # Error message if invalid