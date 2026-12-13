"""Pydantic v2 schemas for Experiments, Matrix generation & Background Jobs."""

from typing import Optional

from pydantic import BaseModel, Field


class GenerateMatrixRequest(BaseModel):
    experiment_id: str = Field(default="exp_main_144", min_length=1, max_length=100)
    repetitions: int = Field(default=3, ge=1, le=5)
    seed: int = 42
    overwrite: bool = False


class SingleRunRequest(BaseModel):
    ide_name: str
    task_id: str
    condition: str = "text_only"
    run_id: Optional[str] = None
    timeout_seconds: int = Field(default=180, ge=30, le=600)
    quiet_period_seconds: int = Field(default=10, ge=3, le=60)


class BatchRunRequest(BaseModel):
    experiment_id: str = "exp_main_144"
    ide_filter: Optional[str] = None
    task_filter: Optional[str] = None
    limit: Optional[int] = Field(default=None, ge=1, le=144)
    retry_failed: bool = False
    cooldown_seconds: Optional[int] = Field(default=None, ge=0, le=60)
