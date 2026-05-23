"""FastAPI routes for task management."""

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from ..models.task import Task, TaskCreate, TaskResponse, TaskStatus, TaskType, TaskUpdate
from ..scheduler.scheduler import add_scheduled_job, remove_scheduled_job, run_task_now
from ..storage.history import execution_history
from ..storage.redis import storage

router = APIRouter(prefix="/tasks", tags=["tasks"])


def task_to_response(task: Task) -> TaskResponse:
    """Convert Task model to TaskResponse."""
    return TaskResponse(
        id=task.id,
        name=task.name,
        description=task.description,
        task_type=task.task_type,
        schedule=task.schedule,
        command=task.command,
        status=task.status,
        enabled=task.enabled,
        created_at=task.created_at,
        updated_at=task.updated_at,
        last_run_at=task.last_run_at,
        next_run_at=task.next_run_at,
        retry_count=task.retry_count,
        max_retries=task.max_retries,
        metadata=task.metadata,
    )


class InvalidTaskResponse(BaseModel):
    """Response model for invalid/unknown tasks."""

    id: str
    task_type: str
    name: str | None = None
    command: str | None = None
    is_valid: bool = False
    message: str = "Invalid task type"


class AllTasksResponse(BaseModel):
    """Response model for all tasks including invalid ones."""

    valid_tasks: list[TaskResponse]
    invalid_tasks: list[InvalidTaskResponse]


@router.get("", response_model=list[TaskResponse])
async def list_tasks() -> list[TaskResponse]:
    """List all valid tasks."""
    tasks = storage.get_all_tasks()
    return [task_to_response(t) for t in tasks]


@router.get("/all", response_model=AllTasksResponse)
async def list_all_tasks() -> AllTasksResponse:
    """List all tasks including invalid ones (for cleanup)."""
    # Get valid tasks
    valid_tasks = storage.get_all_tasks()

    # Get invalid tasks
    invalid_tasks = []
    for task_id, data in storage.get_invalid_tasks():
        invalid_tasks.append(InvalidTaskResponse(
            id=task_id,
            task_type=data.get("task_type", "unknown"),
            name=data.get("name"),
            command=data.get("command"),
            message=f"Unknown task type: {data.get('task_type', 'unknown')}. Use DELETE to remove.",
        ))

    return AllTasksResponse(
        valid_tasks=[task_to_response(t) for t in valid_tasks],
        invalid_tasks=invalid_tasks,
    )


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(task_create: TaskCreate) -> TaskResponse:
    """Create a new task."""
    # Only allow scheduled or async for new tasks
    if task_create.task_type not in (TaskType.SCHEDULED, TaskType.ASYNC):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid task type. Only 'scheduled' and 'async' are allowed.",
        )

    task = Task(
        id=str(uuid.uuid4()),
        name=task_create.name,
        description=task_create.description,
        task_type=task_create.task_type,
        schedule=task_create.schedule,
        command=task_create.command,
        max_retries=task_create.max_retries,
        enabled=task_create.enabled,
        metadata=task_create.metadata,
    )

    # Validate scheduled task has cron expression
    if task.task_type == TaskType.SCHEDULED and not task.schedule:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Scheduled tasks require a cron expression",
        )

    # Register with scheduler if scheduled task
    if task.task_type == TaskType.SCHEDULED:
        try:
            add_scheduled_job(task)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            )

    storage.create_task(task)
    return task_to_response(task)


# Execution history endpoints - must be before /{task_id}

class ExecutionResponse(BaseModel):
    """Execution record response model."""

    id: str
    task_id: str
    status: str
    started_at: str
    ended_at: str | None
    duration: float | None
    exit_code: int | None


class ExecutionStatsResponse(BaseModel):
    """Execution statistics response model."""

    total: int
    completed: int
    failed: int
    running: int
    skipped: int
    success_rate: float
    avg_duration: float


class PaginatedExecutionsResponse(BaseModel):
    """Paginated execution records response model."""

    records: list[ExecutionResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


@router.get("/executions", response_model=list[ExecutionResponse])
async def list_executions(limit: int = 100) -> list[ExecutionResponse]:
    """Get recent executions across all tasks."""
    records = execution_history.get_all_executions(limit=limit)
    return [ExecutionResponse(**r) for r in records]


@router.get("/stats", response_model=ExecutionStatsResponse)
async def get_stats() -> ExecutionStatsResponse:
    """Get overall execution statistics."""
    stats = execution_history.get_execution_stats()
    return ExecutionStatsResponse(**stats)


# Task-specific endpoints

@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str) -> TaskResponse:
    """Get a task by ID."""
    task = storage.get_task(task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found",
        )
    return task_to_response(task)


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: str, task_update: TaskUpdate) -> TaskResponse:
    """Update a task."""
    task = storage.get_task(task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found",
        )

    # Update fields
    if task_update.name is not None:
        task.name = task_update.name
    if task_update.description is not None:
        task.description = task_update.description
    if task_update.schedule is not None:
        task.schedule = task_update.schedule
    if task_update.command is not None:
        task.command = task_update.command
    if task_update.max_retries is not None:
        task.max_retries = task_update.max_retries
    if task_update.enabled is not None:
        task.enabled = task_update.enabled
    if task_update.metadata is not None:
        task.metadata = task_update.metadata

    # Handle scheduler registration based on enabled status
    if task.task_type == TaskType.SCHEDULED and task.schedule:
        if task.enabled:
            # Re-add job to scheduler if enabled
            try:
                add_scheduled_job(task)
            except ValueError as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=str(e),
                )
        else:
            # Remove job from scheduler if disabled
            remove_scheduled_job(task.id)

    task.updated_at = datetime.now(timezone.utc)
    storage.update_task(task)
    return task_to_response(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: str) -> None:
    """Delete a task (works for both valid and invalid tasks)."""
    # Try to get the task first
    task = storage.get_task(task_id)

    # Delete regardless of whether task is valid or not
    storage.delete_task(task_id)

    # Remove from scheduler if it was a valid scheduled task
    if task and task.task_type == TaskType.SCHEDULED:
        remove_scheduled_job(task_id)


@router.post("/{task_id}/run", response_model=TaskResponse)
async def run_task(task_id: str) -> TaskResponse:
    """Manually trigger a task."""
    task = storage.get_task(task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found",
        )

    await run_task_now(task)
    updated_task = storage.get_task(task_id)
    return task_to_response(updated_task)


@router.get("/{task_id}/executions", response_model=PaginatedExecutionsResponse)
async def get_task_executions(
    task_id: str,
    page: int = 1,
    page_size: int = 10,
) -> PaginatedExecutionsResponse:
    """Get paginated execution history for a specific task."""
    offset = (page - 1) * page_size
    records = execution_history.get_task_executions(task_id, limit=page_size, offset=offset)
    total = execution_history.get_task_executions_count(task_id)
    total_pages = (total + page_size - 1) // page_size if total > 0 else 1

    return PaginatedExecutionsResponse(
        records=[ExecutionResponse(**r) for r in records],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{task_id}/stats", response_model=ExecutionStatsResponse)
async def get_task_stats(task_id: str) -> ExecutionStatsResponse:
    """Get execution statistics for a specific task."""
    stats = execution_history.get_execution_stats(task_id=task_id)
    return ExecutionStatsResponse(**stats)