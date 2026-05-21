"""CLI interface using Typer."""

import asyncio
import json
import sys
import uuid
from datetime import datetime

import typer
from typing_extensions import Annotated

from .config import settings
from .logging_config import get_logger, setup_logging
from .models.task import Task, TaskCreate, TaskResponse, TaskStatus, TaskType, TaskUpdate
from .scheduler.scheduler import add_scheduled_job, remove_scheduled_job, start_scheduler
from .scheduler.worker import Worker
from .storage.redis import storage

# Setup logging for CLI
setup_logging()
logger = get_logger(__name__)

app = typer.Typer(help="Task Scheduling System CLI")


def task_response_to_dict(task: TaskResponse) -> dict:
    """Convert TaskResponse to dict for display."""
    return {
        "id": task.id,
        "name": task.name,
        "description": task.description,
        "task_type": task.task_type.value,
        "schedule": task.schedule,
        "command": task.command,
        "status": task.status.value,
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat(),
        "last_run_at": task.last_run_at.isoformat() if task.last_run_at else None,
        "next_run_at": task.next_run_at.isoformat() if task.next_run_at else None,
        "retry_count": task.retry_count,
        "max_retries": task.max_retries,
    }


@app.command()
def list_tasks():
    """List all tasks."""
    logger.info("Listing all tasks")
    tasks = storage.get_all_tasks()
    if not tasks:
        typer.echo("No tasks found.")
        return

    for task in tasks:
        typer.echo(f"[{task.status.value}] {task.name} (ID: {task.id})")
        typer.echo(f"  Type: {task.task_type.value}")
        if task.schedule:
            typer.echo(f"  Schedule: {task.schedule}")
        typer.echo(f"  Command: {task.command}")


@app.command()
def create_task(
    name: str,
    task_type: TaskType,
    command: str,
    schedule: Annotated[str | None, typer.Option(help="Cron expression for scheduled tasks")] = None,
    description: Annotated[str | None, typer.Option(help="Task description")] = None,
    max_retries: Annotated[int, typer.Option(help="Max retry attempts")] = 3,
):
    """Create a new task."""
    logger.info(f"Creating task: {name} (type: {task_type.value})")

    # Validate scheduled task
    if task_type == TaskType.SCHEDULED and not schedule:
        typer.echo("Error: Scheduled tasks require a cron expression", err=True)
        raise typer.Exit(1)

    task = Task(
        id=str(uuid.uuid4()),
        name=name,
        description=description,
        task_type=task_type,
        schedule=schedule,
        command=command,
        max_retries=max_retries,
    )

    try:
        if task_type == TaskType.SCHEDULED:
            add_scheduled_job(task)
        storage.create_task(task)
        logger.info(f"Task created: {task.id}")
        typer.echo(f"Task created: {task.id}")
    except Exception as e:
        logger.error(f"Error creating task: {e}")
        typer.echo(f"Error creating task: {e}", err=True)
        raise typer.Exit(1)


@app.command()
def get_task(task_id: str):
    """Get task details."""
    logger.info(f"Getting task: {task_id}")
    task = storage.get_task(task_id)
    if not task:
        logger.warning(f"Task not found: {task_id}")
        typer.echo(f"Task not found: {task_id}", err=True)
        raise typer.Exit(1)

    data = {
        "id": task.id,
        "name": task.name,
        "description": task.description,
        "task_type": task.task_type.value,
        "schedule": task.schedule,
        "command": task.command,
        "status": task.status.value,
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat(),
        "last_run_at": task.last_run_at.isoformat() if task.last_run_at else None,
        "next_run_at": task.next_run_at.isoformat() if task.next_run_at else None,
        "retry_count": task.retry_count,
        "max_retries": task.max_retries,
        "metadata": task.metadata,
    }
    typer.echo(json.dumps(data, indent=2))


@app.command()
def delete_task(task_id: str):
    """Delete a task."""
    logger.info(f"Deleting task: {task_id}")
    task = storage.get_task(task_id)
    if not task:
        logger.warning(f"Task not found: {task_id}")
        typer.echo(f"Task not found: {task_id}", err=True)
        raise typer.Exit(1)

    if task.task_type == TaskType.SCHEDULED:
        remove_scheduled_job(task_id)

    storage.delete_task(task_id)
    logger.info(f"Task deleted: {task_id}")
    typer.echo(f"Task deleted: {task_id}")


@app.command()
def run_task(task_id: str):
    """Manually trigger a task."""
    from .scheduler.scheduler import run_task_now

    logger.info(f"Manually triggering task: {task_id}")
    task = storage.get_task(task_id)
    if not task:
        logger.warning(f"Task not found: {task_id}")
        typer.echo(f"Task not found: {task_id}", err=True)
        raise typer.Exit(1)

    asyncio.run(run_task_now(task))
    logger.info(f"Task triggered: {task_id}")
    typer.echo(f"Task triggered: {task_id}")


@app.command()
def worker_start():
    """Start the async task worker."""
    logger.info("Starting worker via CLI")
    if not storage.ping():
        logger.error("Cannot connect to Redis")
        typer.echo("Error: Cannot connect to Redis", err=True)
        raise typer.Exit(1)

    typer.echo("Starting worker...")
    worker = Worker()

    try:
        asyncio.run(worker.run())
    except KeyboardInterrupt:
        worker.stop()
        logger.info("Worker stopped via CLI")
        typer.echo("Worker stopped.")


@app.command()
def health():
    """Check system health."""
    logger.info("Health check requested")
    redis_ok = storage.ping()
    if redis_ok:
        typer.echo("Redis: OK")
    else:
        logger.warning("Redis health check failed")
        typer.echo("Redis: FAILED", err=True)


def main():
    """Main entry point."""
    app()


if __name__ == "__main__":
    main()