"""Shared Pydantic v2 response envelopes and serialization helpers."""

import math
from pathlib import Path
from typing import Any, Dict, Generic, List, Optional, TypeVar

import numpy as np
import pandas as pd
from pydantic import BaseModel

T = TypeVar("T")


class ErrorDetail(BaseModel):
    code: str
    message: str
    detail: Optional[Any] = None


class ErrorResponse(BaseModel):
    success: bool = False
    error: ErrorDetail


class ApiResponse(BaseModel, Generic[T]):
    success: bool = True
    data: T
    message: Optional[str] = None


def sanitize_for_json(value: Any) -> Any:
    """Chuyển đổi đệ quy NaN/Inf và kiểu dữ liệu NumPy sang kiểu Python thuần hợp lệ JSON."""
    if value is None:
        return None
    if isinstance(value, (bool, str)):
        return value
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        fval = float(value)
        return None if (math.isnan(fval) or math.isinf(fval)) else fval
    if isinstance(value, dict):
        return {str(k): sanitize_for_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [sanitize_for_json(v) for v in value]
    return value


def df_to_records(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Chuyển DataFrame sang list[dict] đã loại bỏ hoàn toàn NaN/Inf."""
    if df is None or df.empty:
        return []
    return [sanitize_for_json(row) for row in df.to_dict(orient="records")]


def to_asset_url(rel_path: str, base_dir: Optional[Path] = None) -> str:
    """Chuẩn hóa đường dẫn thiết kế/kết xuất sang URL tĩnh HTTP (/assets/...)."""
    if not rel_path:
        return ""
    norm = str(rel_path).replace("\\", "/").lstrip("/")
    if base_dir is not None:
        base_posix = base_dir.resolve().as_posix().rstrip("/") + "/"
        if norm.lower().startswith(base_posix.lower()):
            norm = norm[len(base_posix):]
    if norm.startswith("assets/"):
        return f"/{norm}"
    return f"/assets/{norm}"


def safe_resolve_under(parent_dir: Path, child_rel_path: str) -> Path:
    """Giải quyết đường dẫn con nằm trong parent_dir, chặn tấn công Path Traversal."""
    base = parent_dir.resolve()
    clean_rel = child_rel_path.replace("\\", "/").lstrip("/")
    target = (base / clean_rel).resolve()
    if not target.is_relative_to(base):
        raise ValueError("Đường dẫn file không hợp lệ (vượt ra ngoài thư mục cho phép).")
    return target
