"""Configuration management using pydantic-settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(env_prefix="TASK_SCHEDULING_")

    # Redis settings
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: str | None = None

    # API settings
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Worker settings
    worker_poll_interval: float = 1.0
    worker_max_retries: int = 3

    # Scripts directory
    scripts_path: str = "scripts"

    # Logging settings
    log_level: str = "INFO"
    log_dir: str = "logs"
    log_max_bytes: int = 10 * 1024 * 1024  # 10MB
    log_backup_count: int = 5
    log_queue_size: int = 10000  # Log queue size

    # Scheduler settings
    scheduler_max_workers: int = 20  # Max concurrent task executions
    scheduler_job_coalesce: bool = True  # Merge missed executions into one
    scheduler_misfire_grace_time: int = 60  # Grace time for missed jobs (seconds)

    @property
    def redis_url(self) -> str:
        """Get Redis connection URL."""
        if self.redis_password:
            return f"redis://:{self.redis_password}@{self.redis_host}:{self.redis_port}/{self.redis_db}"
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"


settings = Settings()