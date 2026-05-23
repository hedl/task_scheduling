"""Async task worker that processes tasks from Redis queue."""

import asyncio
import subprocess
from datetime import datetime, timezone

from ..config import settings
from ..logging_config import get_logger
from ..models.task import Task, TaskStatus
from ..storage.history import execution_history
from ..storage.redis import storage

logger = get_logger(__name__)


def _execute_command(command: str) -> tuple[int, str, str]:
    """Execute a command and return exit code, stdout, stderr."""
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=300,
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Command timed out"
    except Exception as e:
        return -1, "", str(e)


class Worker:
    """Worker that processes async tasks from the queue."""

    def __init__(self) -> None:
        """Initialize worker."""
        self._running = False

    async def process_task(self, task: Task) -> None:
        """Process a single task."""
        logger.info(f"Processing async task: {task.name} (ID: {task.id})")

        # Record execution start
        start_time = datetime.now(timezone.utc)
        execution_status = "failed"

        # Update status to running
        task.status = TaskStatus.RUNNING
        task.last_run_at = start_time
        storage.update_task(task)

        # Execute command
        exit_code, stdout, stderr = _execute_command(task.command)

        # Record execution end
        end_time = datetime.now(timezone.utc)

        # Determine execution status
        if exit_code == 0:
            execution_status = "completed"
            task.status = TaskStatus.COMPLETED
            logger.info(f"Task {task.id} completed successfully")
        else:
            execution_status = "failed"
            task.status = TaskStatus.FAILED
            task.retry_count += 1
            logger.error(f"Task {task.id} failed (attempt {task.retry_count}): {stderr}")

            # Requeue if retries remaining
            if task.retry_count < task.max_retries:
                storage.requeue_task(task.id)
                task.status = TaskStatus.PENDING
                logger.info(f"Task {task.id} requeued for retry")
                execution_status = "retry"

        storage.update_task(task)

        # Record execution history
        execution_history.add_execution(
            task_id=task.id,
            status=execution_status,
            started_at=start_time,
            ended_at=end_time,
            exit_code=exit_code,
            stdout=stdout,
            stderr=stderr,
        )

    async def run(self) -> None:
        """Run the worker loop."""
        self._running = True
        logger.info("Worker started, polling for tasks...")

        while self._running:
            try:
                # Non-blocking poll for next task
                task_id = storage.dequeue_task(timeout=0)
                if task_id:
                    task = storage.get_task(task_id)
                    if task:
                        await self.process_task(task)
                    else:
                        logger.warning(f"Task {task_id} not found in storage")
                else:
                    # No task available, wait before polling again
                    await asyncio.sleep(settings.worker_poll_interval)
            except Exception as e:
                logger.error(f"Error processing task: {e}")
                await asyncio.sleep(1)

    def stop(self) -> None:
        """Stop the worker."""
        self._running = False
        logger.info("Worker stopped")


async def start_worker() -> Worker:
    """Start the worker in a background task."""
    worker = Worker()
    asyncio.create_task(worker.run())
    return worker