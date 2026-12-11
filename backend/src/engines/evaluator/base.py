"""Base Pydantic models and abstract interface for pure evaluation metrics."""

import abc
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class MetricResult(BaseModel):
    """Cấu trúc dữ liệu Pydantic v2 chuẩn cho kết quả chấm điểm một tiêu chí."""

    metric_name: str
    score: float = Field(ge=0.0, le=100.0, description="Điểm chuẩn hóa từ 0.0 đến 100.0")
    raw_value: Dict[str, Any] = Field(default_factory=dict)
    issues: List[str] = Field(default_factory=list)


class BaseMetric(abc.ABC):
    """Lớp cơ sở trừu tượng cho các module đánh giá thuần túy."""

    def __init__(self, name: str):
        self.name = name

    @abc.abstractmethod
    def evaluate(self, run_dir: Path, task_meta: Optional[Any] = None) -> MetricResult:
        pass
