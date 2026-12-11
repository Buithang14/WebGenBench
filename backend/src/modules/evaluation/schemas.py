"""Pydantic v2 schemas for Evaluation, Scoring Config, System Settings & Blind Rating."""

from typing import Dict, Optional

from pydantic import BaseModel, Field


class WeightsPayload(BaseModel):
    html_validity: float = Field(ge=0.0, le=1.0)
    accessibility: float = Field(ge=0.0, le=1.0)
    responsive: float = Field(ge=0.0, le=1.0)
    design_similarity: float = Field(ge=0.0, le=1.0)
    code_quality: float = Field(ge=0.0, le=1.0)
    runtime_cleanliness: float = Field(ge=0.0, le=1.0)


class ToolUpdateItem(BaseModel):
    fixed_model: str
    agent_name: str


class SystemConfigPayload(BaseModel):
    executables: Dict[str, str]
    timing: Dict[str, int]
    tools: Dict[str, ToolUpdateItem]


class SubmitRatingRequest(BaseModel):
    blind_code: str = Field(min_length=1)
    rater_id: str = Field(min_length=1, max_length=50)
    layout_score: int = Field(ge=1, le=5)
    aesthetics_score: int = Field(ge=1, le=5)
    readability_score: int = Field(ge=1, le=5)
    completeness_score: int = Field(ge=1, le=5)
    comment: Optional[str] = None
