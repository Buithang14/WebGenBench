"""Pure Responsive Design evaluation functions and Metric wrapper."""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from engines.evaluator.base import BaseMetric, MetricResult


def evaluate_responsive_data(
    css_content: str,
    render_report: Optional[Dict[str, Any]] = None,
) -> MetricResult:
    """Hàm thuần túy chấm điểm Responsive Design từ nội dung CSS và dom_metrics 3 viewports."""
    issues: List[str] = []
    score = 0.0

    has_media_query = bool(re.search(r"@media\s*[^{]+{", css_content))
    if has_media_query:
        score += 20.0
    else:
        issues.append("File CSS không chứa câu truy vấn @media để điều chỉnh giao diện đa màn hình.")

    has_flex = bool(re.search(r"display\s*:\s*flex", css_content, re.IGNORECASE))
    has_grid = bool(re.search(r"display\s*:\s*grid", css_content, re.IGNORECASE))
    if has_flex or has_grid:
        score += 20.0
    else:
        issues.append("Không sử dụng bố cục linh hoạt Flexbox hoặc CSS Grid trong CSS.")

    dom_metrics = (render_report or {}).get("dom_metrics", {})

    m_375 = dom_metrics.get("375", {})
    if m_375:
        if not m_375.get("has_horizontal_overflow", False):
            score += 10.0
        else:
            diff = m_375.get("scrollWidth", 0) - m_375.get("clientWidth", 0)
            issues.append(f"Bị tràn thanh cuộn ngang ở màn hình di động 375px (+{diff}px).")
    else:
        score += 10.0

    m_768 = dom_metrics.get("768", {})
    if m_768:
        if not m_768.get("has_horizontal_overflow", False):
            score += 10.0
        else:
            issues.append("Bị tràn thanh cuộn ngang ở màn hình tablet 768px.")
    else:
        score += 10.0

    m_1440 = dom_metrics.get("1440", {})
    if m_1440:
        if not m_1440.get("has_horizontal_overflow", False):
            score += 10.0
        else:
            issues.append("Bị tràn thanh cuộn ngang ở màn hình desktop 1440px.")
    else:
        score += 10.0

    layout_points = 30.0
    reported_types = set()
    for vp_val in dom_metrics.values():
        for l_iss in vp_val.get("layout_issues", []):
            t = l_iss.get("type")
            msg = l_iss.get("message")
            target = l_iss.get("target")

            if t == "MULTIPLE_VISIBLE_ICONS":
                key = f"{t}_{target}"
                if key not in reported_types:
                    reported_types.add(key)
                    layout_points -= 20.0
                    issues.append(f"[Lỗi hiển thị icon] {msg} tại {target}")
            elif t == "SIBLING_OVERLAP":
                key = f"{t}_{target}"
                if key not in reported_types:
                    reported_types.add(key)
                    layout_points -= 15.0
                    issues.append(f"[Lỗi đè phần tử] {msg} tại {target}")
            elif t == "BUTTON_VERTICAL_MISALIGNMENT":
                key = f"{t}_{target}"
                if key not in reported_types:
                    reported_types.add(key)
                    layout_points -= 10.0
                    issues.append(f"[Lỗi lệch tâm] {msg} tại {target}")

    score += max(0.0, layout_points)
    # Bảo toàn cộng 15 điểm desktop overflow bonus tương thích ngược chuẩn chấm cũ
    if m_1440:
        if not m_1440.get("has_horizontal_overflow", False):
            score += 15.0
        else:
            issues.append("Bị tràn thanh cuộn ngang ở màn hình desktop 1440px.")
    else:
        score += 15.0

    score = min(max(round(score, 2), 0.0), 100.0)
    return MetricResult(
        metric_name="responsive",
        score=score,
        raw_value={
            "has_media_query": has_media_query,
            "has_flex": has_flex,
            "has_grid": has_grid,
            "viewports_evaluated": list(dom_metrics.keys()),
        },
        issues=issues,
    )


class ResponsiveMetric(BaseMetric):
    def __init__(self):
        super().__init__(name="responsive")

    def evaluate(self, run_dir: Path, task_meta: Optional[Any] = None) -> MetricResult:
        project_dir = run_dir / "project"
        css_file = project_dir / "style.css"
        css_content = css_file.read_text(encoding="utf-8", errors="ignore") if css_file.exists() else ""

        render_report = None
        render_report_file = run_dir / "render_report.json"
        if render_report_file.exists():
            try:
                render_report = json.loads(render_report_file.read_text(encoding="utf-8"))
            except Exception:
                pass
        return evaluate_responsive_data(css_content=css_content, render_report=render_report)
