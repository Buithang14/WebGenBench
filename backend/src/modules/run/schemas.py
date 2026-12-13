"""Pydantic v2 schemas for the Run module."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RunSummary(BaseModel):
    run_id: str
    ide_name: str
    task_id: str
    prompt_condition: str
    status: str
    duration_seconds: float
    total_loc: int = 0
    weighted_total_score: Optional[float] = None
    start_time: Optional[str] = None


class RunFileMeta(BaseModel):
    path: str
    name: str
    language: str
    size_bytes: int
    lines: int


class RunFileContent(RunFileMeta):
    content: str


class RuntimeErrorsSummary(BaseModel):
    console_errors: List[Any] = Field(default_factory=list)
    page_errors: List[Any] = Field(default_factory=list)
    failed_requests: List[Any] = Field(default_factory=list)
    console_warnings: List[Any] = Field(default_factory=list)


class RunDetailTrace(BaseModel):
    run: Dict[str, Any]
    task: Dict[str, Any]
    project: Dict[str, Any]
    screenshots: List[Dict[str, Any]]
    automatic_metrics: Dict[str, Any]
    score: Dict[str, Any]
    human_ratings: List[Dict[str, Any]]
    reference_image_url: Optional[str] = None
    reference_image_name: Optional[str] = None
    has_render_report: bool = False
    runtime_errors: RuntimeErrorsSummary = Field(default_factory=RuntimeErrorsSummary)
