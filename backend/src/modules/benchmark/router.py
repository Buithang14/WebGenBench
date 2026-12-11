"""Thin FastAPI router for Experiments & Background Jobs."""

from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query

from common.database import DatabaseSessionManager
from common.dependencies import get_base_dir, get_config_dir, get_db_manager, get_job_manager
from common.schemas import ApiResponse
from modules.benchmark.schemas import BatchRunRequest, GenerateMatrixRequest, SingleRunRequest
from modules.benchmark.service import BenchmarkService, JobManager

router = APIRouter(tags=["experiments"])


def _get_service(
    base_dir: Path = Depends(get_base_dir),
    config_dir: Path = Depends(get_config_dir),
    db_manager: DatabaseSessionManager = Depends(get_db_manager),
    job_manager: JobManager = Depends(get_job_manager),
) -> BenchmarkService:
    return BenchmarkService(
        db_manager=db_manager,
        job_manager=job_manager,
        base_dir=base_dir,
        config_dir=config_dir,
    )


@router.get("/api/experiments", response_model=ApiResponse[List[Dict[str, Any]]])
def list_experiments(service: BenchmarkService = Depends(_get_service)) -> ApiResponse[List[Dict[str, Any]]]:
    return ApiResponse(data=service.list_experiments())


@router.post("/api/experiments/matrix", response_model=ApiResponse[Dict[str, Any]])
def generate_matrix_endpoint(
    payload: GenerateMatrixRequest,
    service: BenchmarkService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(
        data=service.generate_matrix(payload),
        message="Đã sinh ma trận thực nghiệm.",
    )


@router.get("/api/experiments/{experiment_id}/status", response_model=ApiResponse[Dict[str, Any]])
def get_experiment_status(
    experiment_id: str,
    ide: Optional[str] = Query(default=None),
    task: Optional[str] = Query(default=None),
    service: BenchmarkService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(data=service.get_experiment_status(experiment_id, ide=ide, task=task))


@router.get("/api/jobs/active", response_model=ApiResponse[Dict[str, Any]])
def get_active_job(service: BenchmarkService = Depends(_get_service)) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(data=service.get_active_job())


@router.get("/api/jobs/{job_id}", response_model=ApiResponse[Dict[str, Any]])
def get_job_detail(
    job_id: str,
    service: BenchmarkService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(data=service.get_job_detail(job_id))


@router.post("/api/jobs/single-run", status_code=202, response_model=ApiResponse[Dict[str, Any]])
def trigger_single_run(
    payload: SingleRunRequest,
    service: BenchmarkService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(data=service.start_single_run(payload), message="Đã đưa job single-run vào hàng đợi.")


@router.post("/api/jobs/re-evaluate/{run_id}", status_code=202, response_model=ApiResponse[Dict[str, Any]])
def trigger_re_evaluate(
    run_id: str,
    task_id: Optional[str] = Query(default=None),
    service: BenchmarkService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(
        data=service.start_re_evaluate(run_id=run_id, task_id=task_id),
        message=f"Đã đưa job chấm điểm lại '{run_id}' vào hàng đợi.",
    )


@router.post("/api/jobs/batch-run", status_code=202, response_model=ApiResponse[Dict[str, Any]])
def trigger_batch_run(
    payload: BatchRunRequest,
    service: BenchmarkService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(data=service.start_batch_run(payload), message="Đã đưa batch job vào hàng đợi.")


@router.post("/api/jobs/{job_id}/cancel", response_model=ApiResponse[Dict[str, Any]])
def cancel_job_endpoint(
    job_id: str,
    service: BenchmarkService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(data=service.cancel_job(job_id))
