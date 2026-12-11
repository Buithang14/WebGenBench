"""Thin FastAPI router for Run Inspector & project files."""

from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse

from common.database import DatabaseSessionManager
from common.dependencies import get_base_dir, get_db_manager
from common.schemas import ApiResponse
from modules.run.service import RunService

router = APIRouter(prefix="/api/runs", tags=["runs"])


def _get_service(
    base_dir: Path = Depends(get_base_dir),
    db_manager: DatabaseSessionManager = Depends(get_db_manager),
) -> RunService:
    return RunService(db_manager=db_manager, base_dir=base_dir)


@router.get("", response_model=ApiResponse[List[Dict[str, Any]]])
def list_runs(
    ide: Optional[str] = Query(default=None),
    task_id: Optional[str] = Query(default=None),
    condition: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    service: RunService = Depends(_get_service),
) -> ApiResponse[List[Dict[str, Any]]]:
    data = service.list_runs(ide=ide, task_id=task_id, condition=condition, status=status)
    return ApiResponse(data=data)


@router.get("/{run_id}", response_model=ApiResponse[Dict[str, Any]])
def get_run_detail(
    run_id: str,
    service: RunService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(data=service.get_run_detail(run_id))


@router.get("/{run_id}/files", response_model=ApiResponse[List[Dict[str, Any]]])
def list_run_files(
    run_id: str,
    service: RunService = Depends(_get_service),
) -> ApiResponse[List[Dict[str, Any]]]:
    return ApiResponse(data=service.list_run_files(run_id))


@router.get("/{run_id}/files/{file_path:path}")
def read_run_file_content(
    run_id: str,
    file_path: str,
    download: bool = Query(default=False),
    service: RunService = Depends(_get_service),
) -> Any:
    file_data = service.read_run_file(run_id=run_id, file_path=file_path)
    if download:
        return PlainTextResponse(
            content=file_data["content"],
            media_type="text/plain; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{file_data["name"]}"'},
        )
    return ApiResponse(data=file_data)
