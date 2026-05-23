"""Task scheduler using APScheduler."""

import asyncio
import os
import signal
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, CancelledError
from datetime import datetime, timezone
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from ..config import settings
from ..logging_config import get_logger
from ..models.task import Task, TaskStatus, TaskType
from ..storage.history import execution_history
from ..storage.redis import storage

logger = get_logger(__name__)

# Global scheduler instance
_scheduler: AsyncIOScheduler | None = None

# Thread pool for executing tasks
_executor: ThreadPoolExecutor | None = None

# Track running tasks: task_id -> process
_running_tasks: dict[str, subprocess.Popen] = {}
_running_tasks_lock = threading.Lock()

# Check platform
IS_WINDOWS = sys.platform == "win32"


def get_executor() -> ThreadPoolExecutor:
    """Get or create the thread pool executor."""
    global _executor
    if _executor is None:
        _executor = ThreadPoolExecutor(
            max_workers=settings.scheduler_max_workers,
            thread_name_prefix="task_"
        )
    return _executor


def shutdown_executor() -> None:
    """Shutdown the thread pool executor."""
    global _executor
    if _executor is not None:
        _executor.shutdown(wait=False, cancel_futures=True)
        _executor = None


def _kill_task_process(task_id: str) -> bool:
    """Kill a running task process if exists."""
    with _running_tasks_lock:
        if task_id in _running_tasks:
            proc = _running_tasks[task_id]
            try:
                if IS_WINDOWS:
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                else:
                    os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            except (ProcessLookupError, PermissionError, FileNotFoundError):
                pass
            except Exception as e:
                logger.error(f"Error killing task {task_id} process: {e}")
            del _running_tasks[task_id]
            logger.info(f"Task {task_id} process killed")
            return True
    return False


def _run_task_in_thread(command: str, task_id: str) -> tuple[int, str, str]:
    """Execute task command in a separate thread."""
    proc = None
    try:
        # Start process
        if IS_WINDOWS:
            proc = subprocess.Popen(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                encoding="utf-8",
                errors="replace",
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
            )
        else:
            proc = subprocess.Popen(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                encoding="utf-8",
                errors="replace",
                start_new_session=True,
            )

        # Store process for potential cancellation
        with _running_tasks_lock:
            _running_tasks[task_id] = proc

        # Wait for completion
        stdout, stderr = proc.communicate(timeout=300)
        exit_code = proc.returncode

        # Remove from tracking
        with _running_tasks_lock:
            if task_id in _running_tasks and _running_tasks[task_id] == proc:
                del _running_tasks[task_id]

        return exit_code, stdout, stderr

    except subprocess.TimeoutExpired:
        if proc:
            try:
                if IS_WINDOWS:
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                else:
                    os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except (ProcessLookupError, PermissionError, FileNotFoundError):
                pass
        with _running_tasks_lock:
            if task_id in _running_tasks:
                del _running_tasks[task_id]
        return -1, "", "Command timed out"

    except Exception as e:
        with _running_tasks_lock:
            if task_id in _running_tasks:
                del _running_tasks[task_id]
        return -1, "", str(e)


def _get_utc_plus_8() -> datetime:
    """Get current time in UTC+8."""
    return datetime.now(timezone.utc).astimezone(timezone.utc).replace(
        hour=datetime.now().hour + 8 - datetime.now(timezone.utc).hour
    )


async def _execute_task(task: Task) -> None:
    """Execute a scheduled task in a thread pool."""
    logger.info(f"Executing scheduled task: {task.name} (ID: {task.id})")

    # Check if task is enabled
    if not task.enabled:
        logger.info(f"Task {task.id} is disabled, skipping execution")
        now = datetime.now(timezone.utc)
        execution_history.add_execution(
            task_id=task.id,
            status="skipped",
            started_at=now,
            ended_at=now,
            exit_code=0,
            stdout="",
            stderr="Task is disabled",
        )
        return

    # Update task status to running
    task.status = TaskStatus.RUNNING
    task.last_run_at = datetime.now(timezone.utc)
    storage.update_task(task)

    # Record execution start
    start_time = datetime.now(timezone.utc)
    execution_status = "failed"
    exit_code = None
    stdout = ""
    stderr = ""

    # Submit task to thread pool
    loop = asyncio.get_event_loop()
    executor = get_executor()

    try:
        # Run blocking task in thread pool
        exit_code, stdout, stderr = await loop.run_in_executor(
            executor,
            _run_task_in_thread,
            task.command,
            task.id
        )
    except CancelledError:
        _kill_task_process(task.id)
        logger.warning(f"Task {task.id} was cancelled")
        execution_status = "skipped"
        return
    except Exception as e:
        logger.error(f"Task {task.id} execution error: {e}")
        _kill_task_process(task.id)
        execution_status = "failed"
        stderr = str(e)

    # Record execution end
    end_time = datetime.now(timezone.utc)

    # Log stdout/stderr output
    if stdout:
        for line in stdout.strip().split('\n'):
            if line:
                logger.info(f"Task {task.id} stdout: {line}")
    if stderr:
        for line in stderr.strip().split('\n'):
            if line:
                logger.warning(f"Task {task.id} stderr: {line}")

    # Determine execution status
    if execution_status == "skipped":
        pass  # Already set
    elif exit_code == 0:
        execution_status = "completed"
        logger.info(f"Task {task.id} completed successfully")
    elif exit_code == -1 and "timed out" in stderr:
        execution_status = "timeout"
        logger.error(f"Task {task.id} timed out")
    else:
        execution_status = "failed"
        logger.error(f"Task {task.id} failed with exit code {exit_code}: {stderr}")

    # Update task status based on result
    if execution_status == "completed":
        task.status = TaskStatus.COMPLETED
    elif execution_status == "timeout":
        task.status = TaskStatus.FAILED
    else:
        task.status = TaskStatus.FAILED

    storage.update_task(task)

    # Record execution history
    execution_history.add_execution(
        task_id=task.id,
        status=execution_status,
        started_at=start_time,
        ended_at=end_time,
        exit_code=exit_code if exit_code else -1,
        stdout=stdout,
        stderr=stderr,
    )


def _parse_cron_schedule(schedule: str) -> dict:
    """Parse cron expression into APScheduler trigger kwargs."""
    parts = schedule.split()
    if len(parts) == 5:
        return {
            "minute": parts[0],
            "hour": parts[1],
            "day": parts[2],
            "month": parts[3],
            "day_of_week": parts[4],
        }
    elif len(parts) == 6:
        return {
            "second": parts[0],
            "minute": parts[1],
            "hour": parts[2],
            "day": parts[3],
            "month": parts[4],
            "day_of_week": parts[5],
        }
    raise ValueError(f"Invalid cron expression: {schedule}")


def get_scheduler() -> AsyncIOScheduler:
    """Get or create the global scheduler instance."""
    global _scheduler
    if _scheduler is None:
        _scheduler = AsyncIOScheduler(
            coalesce=settings.scheduler_job_coalesce,
            misfire_grace_time=settings.scheduler_misfire_grace_time,
        )
    return _scheduler


def start_scheduler() -> None:
    """Start the scheduler and register all scheduled tasks."""
    scheduler = get_scheduler()
    if not scheduler.running:
        scheduler.start()
        logger.info("Scheduler started")

    # Register all scheduled tasks from storage
    for task in storage.get_all_tasks():
        if task.task_type == TaskType.SCHEDULED and task.schedule and task.enabled:
            add_scheduled_job(task)


def shutdown_scheduler() -> None:
    """Shutdown the scheduler."""
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        _scheduler = None
        logger.info("Scheduler shutdown")

    # Shutdown thread pool
    shutdown_executor()


def add_scheduled_job(task: Task) -> str:
    """Add or update a scheduled job."""
    scheduler = get_scheduler()

    # Remove existing job if present
    remove_scheduled_job(task.id)

    # Parse cron expression
    try:
        trigger_kwargs = _parse_cron_schedule(task.schedule)
    except ValueError as e:
        logger.error(f"Invalid schedule for task {task.id}: {e}")
        raise

    # Add new job
    job_id = task.id
    scheduler.add_job(
        _execute_task,
        trigger=CronTrigger(**trigger_kwargs),
        id=job_id,
        args=(task,),
        replace_existing=True,
        max_instances=1,
        coalesce=settings.scheduler_job_coalesce,
        misfire_grace_time=settings.scheduler_misfire_grace_time,
    )

    logger.info(f"Added scheduled job: {task.name} (ID: {task.id})")
    return job_id


def remove_scheduled_job(task_id: str) -> None:
    """Remove a scheduled job."""
    # Kill any running task first
    _kill_task_process(task_id)

    scheduler = get_scheduler()
    try:
        scheduler.remove_job(task_id)
        logger.info(f"Removed scheduled job: {task_id}")
    except Exception:
        pass  # Job may not exist


async def run_task_now(task: Task) -> None:
    """Run a task immediately."""
    if task.task_type == TaskType.SCHEDULED:
        await _execute_task(task)
    else:
        # For async tasks, add to queue
        storage.enqueue_task(task.id)
        logger.info(f"Task {task.id} added to async queue")