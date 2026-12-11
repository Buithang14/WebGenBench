"""Thin FastAPI router for Benchmark Tasks / Prompts."""

from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, UploadFile

from common.database import DatabaseSessionManager
from common.dependencies import get_base_dir, get_db_manager
from common.schemas import ApiResponse
from modules.prompt.schemas import (
    CreateTaskRequest,
    TaskSummary,
    UpdatePromptRequest,
    UpdateRequirementsRequest,
)
from modules.prompt.service import PromptService

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def _get_service(
    base_dir: Path = Depends(get_base_dir),
    db_manager: DatabaseSessionManager = Depends(get_db_manager),
) -> PromptService:
    return PromptService(db_manager=db_manager, base_dir=base_dir)


@router.get("", response_model=ApiResponse[List[TaskSummary]])
def list_tasks(service: PromptService = Depends(_get_service)) -> ApiResponse[List[TaskSummary]]:
    return ApiResponse(data=service.list_tasks())


@router.get("/{task_id}", response_model=ApiResponse[TaskSummary])
def get_task_detail(
    task_id: str,
    service: PromptService = Depends(_get_service),
) -> ApiResponse[TaskSummary]:
    return ApiResponse(data=service.get_task_detail(task_id))


@router.post("", status_code=201, response_model=ApiResponse[TaskSummary])
def create_task_endpoint(
    payload: CreateTaskRequest,
    service: PromptService = Depends(_get_service),
) -> ApiResponse[TaskSummary]:
    created = service.create_task(payload)
    return ApiResponse(data=created, message=f"Đã tạo bài tập '{created.task_id}'.")


@router.put("/{task_id}/prompt", response_model=ApiResponse[TaskSummary])
def update_prompt_endpoint(
    task_id: str,
    payload: UpdatePromptRequest,
    service: PromptService = Depends(_get_service),
) -> ApiResponse[TaskSummary]:
    updated = service.update_prompt(task_id=task_id, prompt_text=payload.prompt_text)
    return ApiResponse(data=updated, message=f"Đã cập nhật prompt cho '{task_id}'.")


@router.put("/{task_id}/requirements", response_model=ApiResponse[TaskSummary])
def update_requirements_endpoint(
    task_id: str,
    payload: UpdateRequirementsRequest,
    service: PromptService = Depends(_get_service),
) -> ApiResponse[TaskSummary]:
    updated = service.update_requirements(
        task_id=task_id,
        ui_requirements=payload.ui_requirements,
        technical_requirements=payload.technical_requirements,
    )
    return ApiResponse(data=updated, message=f"Đã cập nhật yêu cầu cho '{task_id}'.")


@router.post("/{task_id}/reference-image", response_model=ApiResponse[TaskSummary])
async def upload_reference_image_endpoint(
    task_id: str,
    file: UploadFile = File(...),
    service: PromptService = Depends(_get_service),
) -> ApiResponse[TaskSummary]:
    raw_bytes = await file.read()
    updated = service.upload_reference_image(
        task_id=task_id,
        content_type=file.content_type,
        image_bytes=raw_bytes,
    )
    return ApiResponse(data=updated, message=f"Đã cập nhật ảnh mẫu cho '{task_id}'.")
