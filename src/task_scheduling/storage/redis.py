"""Redis storage layer for task management."""

import json
import logging
from datetime import datetime, timezone
from typing import Any

import redis

from ..config import settings
from ..models.task import Task, TaskStatus, TaskType

logger = logging.getLogger(__name__)


class RedisStorage:
    """Redis-based storage for tasks."""

    TASKS_KEY = "tasks"
    TASK_KEY_PREFIX = "task:"
    QUEUE_KEY = "task_queue"

    def __init__(self) -> None:
        """Initialize Redis connection."""
        self._client: redis.Redis | None = None

    @property
    def client(self) -> redis.Redis:
        """Get Redis client (lazy initialization)."""
        if self._client is None:
            self._client = redis.from_url(
                settings.redis_url,
                decode_responses=True,
            )
        return self._client

    def _serialize_task(self, task: Task) -> dict[str, str]:
        """Serialize task to dict with all values as strings for Redis."""
        data = task.model_dump()

        # Convert datetime to ISO format strings
        data["created_at"] = task.created_at.isoformat()
        data["updated_at"] = task.updated_at.isoformat()

        if task.last_run_at:
            data["last_run_at"] = task.last_run_at.isoformat()
        if task.next_run_at:
            data["next_run_at"] = task.next_run_at.isoformat()

        # Convert enums to string values
        data["task_type"] = task.task_type.value
        data["status"] = task.status.value

        # Convert metadata dict to JSON string
        data["metadata"] = json.dumps(task.metadata or {})

        # Convert all values to strings (required for Redis hset)
        result = {}
        for k, v in data.items():
            if v is None:
                continue
            if isinstance(v, dict):
                result[k] = json.dumps(v)
            elif isinstance(v, (datetime,)):
                result[k] = v.isoformat()
            elif not isinstance(v, str):
                result[k] = str(v)
            else:
                result[k] = v

        return result

    def _deserialize_task(self, data: dict[str, str]) -> Task | None:
        """Deserialize task from Redis data. Returns None if invalid."""
        # Check task_type first - if unknown, return None
        task_type_str = data.get("task_type", "")
        if task_type_str not in ("scheduled", "async"):
            logger.warning(f"Skipping task with unknown type: {task_type_str}")
            return None

        try:
            # Parse datetime fields
            if data.get("created_at"):
                data["created_at"] = datetime.fromisoformat(data["created_at"])
            if data.get("updated_at"):
                data["updated_at"] = datetime.fromisoformat(data["updated_at"])
            if data.get("last_run_at"):
                data["last_run_at"] = datetime.fromisoformat(data["last_run_at"])
            if data.get("next_run_at"):
                data["next_run_at"] = datetime.fromisoformat(data["next_run_at"])

            # Parse metadata JSON string
            if data.get("metadata"):
                data["metadata"] = json.loads(data["metadata"])

            return Task(**data)
        except Exception as e:
            logger.error(f"Failed to deserialize task: {e}")
            return None

    def _get_task_raw(self, task_id: str) -> dict[str, str] | None:
        """Get raw task data from Redis without deserialization."""
        key = f"{self.TASK_KEY_PREFIX}{task_id}"
        data = self.client.hgetall(key)
        return data if data else None

    def create_task(self, task: Task) -> Task:
        """Create a new task."""
        key = f"{self.TASK_KEY_PREFIX}{task.id}"
        self.client.hset(key, mapping=self._serialize_task(task))
        self.client.sadd(self.TASKS_KEY, task.id)
        if task.task_type == TaskType.ASYNC:
            self.client.rpush(self.QUEUE_KEY, task.id)
        return task

    def get_task(self, task_id: str) -> Task | None:
        """Get a task by ID."""
        data = self._get_task_raw(task_id)
        if not data:
            return None
        return self._deserialize_task(data)

    def get_all_tasks(self) -> list[Task]:
        """Get all valid tasks."""
        task_ids = self.client.smembers(self.TASKS_KEY)
        tasks = []
        for task_id in task_ids:
            task = self.get_task(task_id)
            if task:
                tasks.append(task)
        return tasks

    def get_all_task_ids(self) -> set[str]:
        """Get all task IDs including invalid ones."""
        return self.client.smembers(self.TASKS_KEY)

    def get_invalid_tasks(self) -> list[tuple[str, dict[str, str]]]:
        """Get all tasks that couldn't be deserialized (invalid types)."""
        task_ids = self.client.smembers(self.TASKS_KEY)
        invalid = []
        for task_id in task_ids:
            data = self._get_task_raw(task_id)
            if data:
                task_type = data.get("task_type", "")
                if task_type not in ("scheduled", "async"):
                    invalid.append((task_id, data))
        return invalid

    def update_task(self, task: Task) -> Task:
        """Update an existing task."""
        task.updated_at = datetime.now(timezone.utc)
        key = f"{self.TASK_KEY_PREFIX}{task.id}"
        self.client.hset(key, mapping=self._serialize_task(task))
        return task

    def delete_task(self, task_id: str) -> bool:
        """Delete a task."""
        key = f"{self.TASK_KEY_PREFIX}{task_id}"
        result = self.client.delete(key)
        self.client.srem(self.TASKS_KEY, task_id)
        return result > 0

    def enqueue_task(self, task_id: str) -> None:
        """Add task to async queue."""
        self.client.rpush(self.QUEUE_KEY, task_id)

    def dequeue_task(self, timeout: float = 0) -> str | None:
        """Get next task from async queue."""
        if timeout > 0:
            result = self.client.blpop(self.QUEUE_KEY, timeout=int(timeout))
            if result:
                return result[1]
        else:
            return self.client.lpop(self.QUEUE_KEY)

    def requeue_task(self, task_id: str) -> None:
        """Re-add task to queue for retry."""
        self.client.rpush(self.QUEUE_KEY, task_id)

    def ping(self) -> bool:
        """Check Redis connection."""
        try:
            return self.client.ping()
        except redis.ConnectionError:
            return False


# Global storage instance
storage = RedisStorage()