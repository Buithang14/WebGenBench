"""FastAPI dependency injection helpers using app.state."""

from pathlib import Path
from typing import Any

from fastapi import Request

from common.config.paths import CONFIGS_DIR, REPO_ROOT
from common.database import DatabaseSessionManager


def get_base_dir(request: Request) -> Path:
    return getattr(request.app.state, "base_dir", REPO_ROOT)


def get_config_dir(request: Request) -> Path:
    return getattr(request.app.state, "config_dir", CONFIGS_DIR)


def get_db_manager(request: Request) -> DatabaseSessionManager:
    db_manager = getattr(request.app.state, "db_manager", None)
    if db_manager is None:
        db_manager = DatabaseSessionManager()
        db_manager.create_all_tables()
        request.app.state.db_manager = db_manager
    return db_manager


def get_job_manager(request: Request) -> Any:
    job_manager = getattr(request.app.state, "job_manager", None)
    if job_manager is None:
        from modules.benchmark.service import JobManager

        db_manager = get_db_manager(request)
        base_dir = get_base_dir(request)
        config_dir = get_config_dir(request)
        job_manager = JobManager(db_manager=db_manager, base_dir=base_dir, config_dir=config_dir)
        request.app.state.job_manager = job_manager
    return job_manager
