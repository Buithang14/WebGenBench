"""Pydantic v2 schemas for the Prompt / Task module."""

from pathlib import Path
from typing import List, Optional, Tuple

from pydantic import BaseModel, ConfigDict, Field


class TaskMeta(BaseModel):
    task_id: str
    name: str
    title_vi: str
    prompt_file: str
    reference_image: str
    expected_files: List[str]
    ui_requirements: List[str] = Field(default_factory=list)
    technical_requirements: List[str] = Field(default_factory=list)


class TaskData(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    meta: TaskMeta
    prompt_text: str
    prompt_path: Path
    reference_image_path: Path
    image_dimensions: Optional[Tuple[int, int]] = None


class TaskSummary(BaseModel):
    task_id: str
    name: str
    title_vi: str
    prompt_file: str
    prompt_text: str
    reference_image: str
    reference_image_url: str
    reference_image_exists: bool
    reference_image_size_kb: Optional[float] = None
    image_dimensions: Optional[List[int]] = None
    expected_files: List[str]
    ui_requirements: List[str]
    technical_requirements: List[str]
    runs_count: int = 0


class CreateTaskRequest(BaseModel):
    task_id: str = Field(min_length=2, max_length=32)
    name: str = Field(min_length=1, max_length=120)
    title_vi: str = Field(min_length=1, max_length=255)
    prompt_text: str = ""
    ui_requirements: Optional[List[str]] = None
    technical_requirements: Optional[List[str]] = None
    expected_files: Optional[List[str]] = None


class UpdatePromptRequest(BaseModel):
    prompt_text: str = Field(min_length=1)


class UpdateRequirementsRequest(BaseModel):
    ui_requirements: List[str]
    technical_requirements: List[str]
