"""Thin FastAPI router for Health, Overview, Analytics & Scientific Exports."""

from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response

from common.database import DatabaseSessionManager
from common.dependencies import get_base_dir, get_config_dir, get_db_manager
from common.schemas import ApiResponse
from modules.report.schemas import HealthStatus
from modules.report.service import ReportService

router = APIRouter(tags=["report"])


def _get_service(
    base_dir: Path = Depends(get_base_dir),
    config_dir: Path = Depends(get_config_dir),
    db_manager: DatabaseSessionManager = Depends(get_db_manager),
) -> ReportService:
    return ReportService(db_manager=db_manager, base_dir=base_dir, config_dir=config_dir)


@router.get("/api/health", response_model=ApiResponse[HealthStatus])
def health_check() -> ApiResponse[HealthStatus]:
    return ApiResponse(data=HealthStatus(status="ok", app="WebGenBench"))


@router.get("/api/overview", response_model=ApiResponse[Dict[str, Any]])
def get_overview(service: ReportService = Depends(_get_service)) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(data=service.get_overview())


@router.get("/api/analytics/experiments", response_model=ApiResponse[List[str]])
def list_analytics_experiments(
    service: ReportService = Depends(_get_service),
) -> ApiResponse[List[str]]:
    return ApiResponse(data=service.list_analytics_experiments())


@router.get("/api/analytics/report", response_model=ApiResponse[Dict[str, Any]])
def get_analytics_report(
    experiment_id: Optional[str] = Query(default=None),
    service: ReportService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(data=service.get_analytics_report(experiment_id=experiment_id))


@router.get("/api/export/csv/{table_key}")
def export_csv(
    table_key: str,
    experiment_id: Optional[str] = Query(default=None),
    service: ReportService = Depends(_get_service),
) -> Response:
    csv_bytes, filename = service.build_csv_export(table_key=table_key, experiment_id=experiment_id)
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/api/export/json")
def export_full_json(
    experiment_id: Optional[str] = Query(default=None),
    service: ReportService = Depends(_get_service),
) -> Response:
    json_bytes, filename = service.build_full_json_export(experiment_id=experiment_id)
    return Response(
        content=json_bytes,
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/api/export/markdown")
def export_markdown(
    experiment_id: Optional[str] = Query(default=None),
    service: ReportService = Depends(_get_service),
) -> Response:
    md_bytes, filename = service.build_markdown_export(experiment_id=experiment_id)
    return Response(
        content=md_bytes,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
