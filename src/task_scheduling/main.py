"""FastAPI application entry point."""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routes import router as tasks_router
from .config import settings
from .logging_config import get_logger, setup_logging, shutdown_logging
from .scheduler.scheduler import shutdown_scheduler, start_scheduler
from .scheduler.worker import start_worker
from .storage.redis import storage

# Setup logging first
setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting Task Scheduling System...")

    # Check Redis connection
    if not storage.ping():
        logger.error("Cannot connect to Redis. Please ensure Redis is running.")
    else:
        logger.info("Connected to Redis")

    # Start scheduler
    try:
        start_scheduler()
    except Exception as e:
        logger.error(f"Failed to start scheduler: {e}")

    # Start worker
    try:
        await start_worker()
    except Exception as e:
        logger.error(f"Failed to start worker: {e}")

    yield

    # Shutdown
    logger.info("Shutting down Task Scheduling System...")
    shutdown_scheduler()
    shutdown_logging()


app = FastAPI(
    title="Task Scheduling System",
    description="A flexible task scheduler with scheduled and async task support",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(tasks_router)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    redis_ok = storage.ping()
    return {
        "status": "healthy" if redis_ok else "degraded",
        "redis": "connected" if redis_ok else "disconnected",
    }


def run_server():
    """Run the server using uvicorn."""
    import uvicorn

    uvicorn.run(
        app,
        host=settings.api_host,
        port=settings.api_port,
        log_level="info",
    )


if __name__ == "__main__":
    run_server()