"""FastAPI application factory for WebGenBench."""

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from common.config import CONFIGS_DIR, DEFAULT_DB_PATH, REPO_ROOT, load_all_configs
from common.database import DatabaseSessionManager
from common.exceptions import register_exception_handlers
from common.logging import logger
from modules.benchmark import JobManager, router as benchmark_router
from modules.evaluation import router as evaluation_router
from modules.prompt import PromptService, router as prompt_router
from modules.report import router as report_router
from modules.run import RunService, router as run_router
from modules.ws import router as ws_router


def _resolve_cors_origins(configured_origins: List[str]) -> List[str]:
    env_origins = os.environ.get("WEBGENBENCH_CORS_ORIGINS", "")
    extra = [item.strip() for item in env_origins.split(",") if item.strip()]
    merged = list(configured_origins)
    for origin in extra:
        if origin not in merged:
            merged.append(origin)
    return merged


def create_app(
    base_dir: Optional[Path] = None,
    db_manager: Optional[DatabaseSessionManager] = None,
    config_dir: Optional[Path] = None,
    job_manager: Optional[JobManager] = None,
    sync_on_startup: bool = True,
) -> FastAPI:
    resolved_base = Path(base_dir).resolve() if base_dir else REPO_ROOT
    resolved_cfg = Path(config_dir).resolve() if config_dir else CONFIGS_DIR

    # Validate YAML configs via Pydantic v2 at app startup
    app_cfg = load_all_configs(config_dir=resolved_cfg)
    cors_origins = _resolve_cors_origins(app_cfg.settings.server.cors_origins)

    @asynccontextmanager
    async def lifespan(app_instance: FastAPI):
        db = app_instance.state.db_manager
        if db is None:
            db = DatabaseSessionManager(resolved_base / "storage" / DEFAULT_DB_PATH.name)
            app_instance.state.db_manager = db

        db.create_all_tables()
        if sync_on_startup:
            PromptService(db, base_dir=resolved_base).sync_all_tasks_from_disk()
            synced_runs = RunService(db, base_dir=resolved_base).sync_missing_outputs(
                resolved_base / "outputs"
            )
            if synced_runs > 0:
                logger.info(f"Đã đồng bộ bổ sung {synced_runs} run từ thư mục outputs/ khi khởi động.")
        yield

    app = FastAPI(
        title="WebGenBench API",
        version="2.0.0",
        description="REST & WebSocket API cho nền tảng nghiên cứu WebGenBench",
        lifespan=lifespan,
    )

    register_exception_handlers(app)

    app.state.base_dir = resolved_base
    app.state.config_dir = resolved_cfg
    app.state.app_config = app_cfg
    app.state.db_manager = db_manager
    app.state.job_manager = job_manager or JobManager(
        db_manager=db_manager,
        base_dir=resolved_base,
        config_dir=resolved_cfg,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    designs_dir = resolved_base / "designs"
    outputs_dir = resolved_base / "outputs"
    designs_dir.mkdir(parents=True, exist_ok=True)
    outputs_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/assets/designs", StaticFiles(directory=str(designs_dir)), name="designs_assets")
    app.mount("/assets/outputs", StaticFiles(directory=str(outputs_dir)), name="outputs_assets")

    app.include_router(report_router)
    app.include_router(prompt_router)
    app.include_router(run_router)
    app.include_router(evaluation_router)
    app.include_router(benchmark_router)
    app.include_router(ws_router)

    dist_dir = resolved_base / "frontend" / "dist"
    if dist_dir.is_dir():
        spa_assets_dir = dist_dir / "spa-assets"
        if spa_assets_dir.is_dir():
            app.mount("/spa-assets", StaticFiles(directory=str(spa_assets_dir)), name="spa_assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str):
            if full_path.startswith(("api/", "ws/", "assets/", "spa-assets/")):
                raise HTTPException(status_code=404, detail="Not found")
            candidate = (dist_dir / full_path).resolve()
            if full_path and candidate.is_relative_to(dist_dir.resolve()) and candidate.is_file():
                return FileResponse(str(candidate))
            index_file = dist_dir / "index.html"
            if index_file.is_file():
                return FileResponse(str(index_file))
            raise HTTPException(status_code=404, detail="Frontend build index.html not found")

    return app


app = create_app()
