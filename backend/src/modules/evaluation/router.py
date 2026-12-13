"""Thin FastAPI routers for Config (/api/config) & Blind Rating (/api/rating)."""

from pathlib import Path
from typing import Any, Dict, List

from fastapi import APIRouter, Depends

from common.database import DatabaseSessionManager
from common.dependencies import get_base_dir, get_config_dir, get_db_manager
from common.schemas import ApiResponse
from modules.evaluation.schemas import SubmitRatingRequest, SystemConfigPayload, WeightsPayload
from modules.evaluation.service import EvaluationService

config_router = APIRouter(prefix="/api/config", tags=["config"])
rating_router = APIRouter(prefix="/api/rating", tags=["rating"])

router = APIRouter()


def _get_service(
    base_dir: Path = Depends(get_base_dir),
    config_dir: Path = Depends(get_config_dir),
    db_manager: DatabaseSessionManager = Depends(get_db_manager),
) -> EvaluationService:
    return EvaluationService(db_manager=db_manager, base_dir=base_dir, config_dir=config_dir)


@config_router.get("/weights", response_model=ApiResponse[Dict[str, Any]])
def get_weights_and_runs_snapshot(
    service: EvaluationService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(data=service.get_weights_and_runs_snapshot())


@config_router.put("/weights", response_model=ApiResponse[Dict[str, Any]])
def update_weights(
    payload: WeightsPayload,
    service: EvaluationService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(
        data=service.update_weights(payload),
        message="Đã cập nhật trọng số và tính lại điểm cho toàn bộ lượt chạy.",
    )


@config_router.post("/weights/reset", response_model=ApiResponse[Dict[str, Any]])
def reset_weights(
    service: EvaluationService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(
        data=service.reset_weights(),
        message="Đã khôi phục trọng số mặc định và tính lại điểm.",
    )


@config_router.post("/weights/simulate", response_model=ApiResponse[Dict[str, Any]])
def simulate_weights(
    payload: WeightsPayload,
    service: EvaluationService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(data=service.simulate_weights(payload))


@config_router.get("/system", response_model=ApiResponse[Dict[str, Any]])
def get_system_config(
    service: EvaluationService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(data=service.get_system_config())


@config_router.put("/system", response_model=ApiResponse[Dict[str, Any]])
def update_system_config(
    payload: SystemConfigPayload,
    service: EvaluationService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(
        data=service.update_system_config(payload),
        message="Đã lưu cấu hình hệ thống.",
    )


@rating_router.get("/samples", response_model=ApiResponse[List[Dict[str, Any]]])
def list_blind_samples(
    service: EvaluationService = Depends(_get_service),
) -> ApiResponse[List[Dict[str, Any]]]:
    return ApiResponse(data=service.list_blind_samples())


@rating_router.get("/samples/{blind_code}", response_model=ApiResponse[Dict[str, Any]])
def get_blind_sample_detail(
    blind_code: str,
    service: EvaluationService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(data=service.get_blind_sample_detail(blind_code))


@rating_router.post("", status_code=201, response_model=ApiResponse[Dict[str, Any]])
def submit_blind_rating(
    payload: SubmitRatingRequest,
    service: EvaluationService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(
        data=service.submit_blind_rating(payload),
        message="Đã lưu phiếu đánh giá định tính ẩn danh.",
    )


@rating_router.get("/agreement", response_model=ApiResponse[Dict[str, Any]])
def get_rating_agreement(
    service: EvaluationService = Depends(_get_service),
) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(data=service.get_rating_agreement())


router.include_router(config_router)
router.include_router(rating_router)
