"""Pure Runtime Cleanliness evaluation functions and Metric wrapper."""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from engines.evaluator.base import BaseMetric, MetricResult


def evaluate_runtime_report_data(render_report: Dict[str, Any]) -> MetricResult:
    """Hàm thuần túy chấm điểm độ sạch runtime từ dictionary render_report."""
    runtime_errors = render_report.get("runtime_errors", {})
    issues: List[str] = []
    score = 100.0

    page_errors = runtime_errors.get("page_errors", [])
    console_errors = runtime_errors.get("console_errors", [])
    failed_requests = runtime_errors.get("failed_requests", [])
    console_warnings = runtime_errors.get("console_warnings", [])

    for err in page_errors:
        score -= 30.0
        issues.append(f"Lỗi ngoại lệ JavaScript (Uncaught PageError): {str(err)[:120]}")

    for err in console_errors:
        score -= 15.0
        issues.append(f"Lỗi Console Error: {str(err)[:120]}")

    for req in failed_requests:
        score -= 15.0
        url = req.get("url", "") if isinstance(req, dict) else str(req)
        fail = req.get("failure", "") if isinstance(req, dict) else ""
        issues.append(f"Lỗi tải tài nguyên thất bại ({fail}): {url}")

    for warn in console_warnings:
        score -= 5.0
        issues.append(f"Cảnh báo Console Warning: {str(warn)[:100]}")

    score = min(max(round(score, 2), 0.0), 100.0)
    return MetricResult(
        metric_name="runtime_cleanliness",
        score=score,
        raw_value={
            "page_errors_count": len(page_errors),
            "console_errors_count": len(console_errors),
            "failed_requests_count": len(failed_requests),
            "console_warnings_count": len(console_warnings),
        },
        issues=issues,
    )


class RuntimeCleanlinessMetric(BaseMetric):
    def __init__(self):
        super().__init__(name="runtime_cleanliness")

    def evaluate(self, run_dir: Path, task_meta: Optional[Any] = None) -> MetricResult:
        report_file = run_dir / "render_report.json"
        if not report_file.exists():
            return MetricResult(
                metric_name=self.name,
                score=50.0,
                raw_value={"warning": "Missing render_report.json"},
                issues=["Chưa có file render_report.json để đánh giá lỗi runtime."],
            )
        try:
            data = json.loads(report_file.read_text(encoding="utf-8"))
        except Exception as exc:
            return MetricResult(
                metric_name=self.name,
                score=0.0,
                raw_value={"error": str(exc)},
                issues=[f"Lỗi đọc render_report.json: {exc}"],
            )
        return evaluate_runtime_report_data(data)
