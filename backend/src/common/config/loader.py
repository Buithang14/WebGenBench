"""Centralized PyYAML + Pydantic v2 configuration loader."""

import math
from pathlib import Path
from typing import Dict, List, Optional

import yaml
from pydantic import BaseModel, Field, field_validator

from common.config.paths import CONFIGS_DIR


class TimingConfig(BaseModel):
    timeout_seconds: int = Field(gt=0)
    quiet_period_seconds: int = Field(gt=0)
    cooldown_seconds: int = Field(ge=0)


class ExecutablesConfig(BaseModel):
    cursor: str
    windsurf: str
    vscode: str


class ServerConfig(BaseModel):
    host: str = "127.0.0.1"
    api_port: int = Field(default=8000, ge=1, le=65535)
    dashboard_port: int = Field(default=8501, ge=1, le=65535)
    cors_origins: List[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:8501",
            "http://127.0.0.1:8501",
        ]
    )


class SettingsConfig(BaseModel):
    executables: ExecutablesConfig
    timing: TimingConfig
    viewports: List[int]
    server: ServerConfig = Field(default_factory=ServerConfig)

    @field_validator("viewports")
    @classmethod
    def validate_viewports(cls, v: List[int]) -> List[int]:
        if not v or any(vp <= 0 for vp in v):
            raise ValueError("Viewports must be a non-empty list of positive integers.")
        return v


class ScoringWeights(BaseModel):
    html_validity: float = Field(ge=0.0, le=1.0)
    accessibility: float = Field(ge=0.0, le=1.0)
    responsive: float = Field(ge=0.0, le=1.0)
    design_similarity: float = Field(ge=0.0, le=1.0)
    code_quality: float = Field(ge=0.0, le=1.0)
    runtime_cleanliness: float = Field(ge=0.0, le=1.0)

    @field_validator("runtime_cleanliness")
    @classmethod
    def validate_total_weight(cls, v: float, info) -> float:
        data = info.data
        required = (
            "html_validity",
            "accessibility",
            "responsive",
            "design_similarity",
            "code_quality",
        )
        if all(k in data for k in required):
            total = sum(float(data[k]) for k in required) + float(v)
            if not math.isclose(total, 1.0, rel_tol=1e-6, abs_tol=1e-6):
                raise ValueError(f"Tổng trọng số các tiêu chí phải bằng 1.0 (Hiện tại: {total:.6f})")
        return v


class ScoringConfig(BaseModel):
    weights: ScoringWeights


class ToolItemConfig(BaseModel):
    name: str
    agent_name: str
    fixed_model: str
    ide_version: Optional[str] = None
    shortcut: str
    description: str


class ToolsConfig(BaseModel):
    tools: Dict[str, ToolItemConfig]


class AppConfig(BaseModel):
    settings: SettingsConfig
    scoring: ScoringConfig
    tools: ToolsConfig


def _read_yaml_file(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy file cấu hình: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_settings(config_dir: Path = CONFIGS_DIR) -> SettingsConfig:
    return SettingsConfig.model_validate(_read_yaml_file(Path(config_dir) / "settings.yaml"))


def load_scoring(config_dir: Path = CONFIGS_DIR) -> ScoringConfig:
    return ScoringConfig.model_validate(_read_yaml_file(Path(config_dir) / "scoring.yaml"))


def load_tools(config_dir: Path = CONFIGS_DIR) -> ToolsConfig:
    return ToolsConfig.model_validate(_read_yaml_file(Path(config_dir) / "tools.yaml"))


def load_all_configs(config_dir: Path = CONFIGS_DIR) -> AppConfig:
    """Nạp và xác thực toàn bộ file cấu hình của hệ thống WebGenBench."""
    return AppConfig(
        settings=load_settings(config_dir),
        scoring=load_scoring(config_dir),
        tools=load_tools(config_dir),
    )
