"""Pure weighted score calculation and evaluation pipeline orchestration."""

import json
from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from pydantic import BaseModel

from common.config.paths import CONFIGS_DIR, DESIGNS_DIR, OUTPUTS_DIR
from common.logging import logger
from engines.browser_render import BrowserRenderer
from engines.evaluator.accessibility import AccessibilityMetric
from engines.evaluator.code_quality import CodeQualityMetric
from engines.evaluator.design_similarity import DesignSimilarityMetric
from engines.evaluator.html_validity import HTMLValidityMetric
from engines.evaluator.responsive import ResponsiveMetric
from engines.evaluator.runtime_cleanliness import RuntimeCleanlinessMetric


class MetricEvaluationItem(BaseModel):
    score: float
    weight: float
    weighted_contribution: float
    raw_value: Dict[str, Any]
    issues: list[str]


class EvaluationReport(BaseModel):
    run_id: str
    task_id: Optional[str] = None
    total_score: float
    weights: Dict[str, float]
    metrics: Dict[str, MetricEvaluationItem]


def load_weights_from_yaml(config_path: Optional[Path] = None) -> Dict[str, float]:
    target = Path(config_path) if config_path else (CONFIGS_DIR / "scoring.yaml")
    if not target.exists():
        raise FileNotFoundError(f"Không tìm thấy file cấu hình trọng số: {target}")
    with open(target, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    weights = data.get("weights", {})
    total_w = sum(weights.values())
    if abs(total_w - 1.0) > 1e-4:
        logger.warning(f"Tổng trọng số không bằng 1.0 (Hiện tại: {total_w:.4f}).")
    return {k: float(v) for k, v in weights.items()}


def calculate_weighted_score(
    metric_scores: Dict[str, float],
    weights: Dict[str, float],
) -> Dict[str, Any]:
    """Hàm thuần túy tính điểm đóng góp từng phần và điểm tổng hợp chuẩn hóa (0–100)."""
    contributions: Dict[str, float] = {}
    total_score = 0.0
    for metric_name, w in weights.items():
        sc = float(metric_scores.get(metric_name, 0.0))
        cb = round(sc * w, 2)
        contributions[metric_name] = cb
        total_score += sc * w
    total_score = min(max(round(total_score, 2), 0.0), 100.0)
    return {
        "weights": weights,
        "contributions": contributions,
        "weighted_total_score": total_score,
    }


def evaluate_run_directory(
    run_id: str,
    *,
    task_id: Optional[str] = None,
    task_meta: Optional[Any] = None,
    base_outputs_dir: Optional[Path] = None,
    designs_dir: Optional[Path] = None,
    scoring_config_path: Optional[Path] = None,
    auto_render: bool = True,
) -> EvaluationReport:
    """Chạy thuần túy 6 bộ đo lường trên outputs/{run_id}/ và lưu metrics_report.json (không phụ thuộc DB)."""
    outputs_root = Path(base_outputs_dir) if base_outputs_dir else OUTPUTS_DIR
    run_dir = (outputs_root / run_id).resolve()
    if not run_dir.exists():
        raise FileNotFoundError(f"Thư mục lần chạy không tồn tại: {run_dir}")

    meta_file = run_dir / "run_metadata.json"
    resolved_task_id = task_id
    if not resolved_task_id and meta_file.exists():
        try:
            run_meta = json.loads(meta_file.read_text(encoding="utf-8"))
            resolved_task_id = run_meta.get("task_id", "T01")
        except Exception:
            resolved_task_id = "T01"

    render_report_file = run_dir / "render_report.json"
    if auto_render and not render_report_file.exists():
        logger.info(f"Chưa có render_report.json cho {run_id}, tiến hành kết xuất Playwright...")
        BrowserRenderer(base_outputs_dir=outputs_root).render_run(run_id)

    weights = load_weights_from_yaml(scoring_config_path)
    metrics_pipeline = [
        HTMLValidityMetric(),
        AccessibilityMetric(),
        ResponsiveMetric(),
        DesignSimilarityMetric(designs_dir=designs_dir or DESIGNS_DIR),
        CodeQualityMetric(),
        RuntimeCleanlinessMetric(),
    ]

    effective_meta = task_meta if task_meta is not None else ({"task_id": resolved_task_id} if resolved_task_id else None)
    metric_results: Dict[str, MetricEvaluationItem] = {}
    metric_raw_scores: Dict[str, float] = {}

    for metric in metrics_pipeline:
        m_res = metric.evaluate(run_dir=run_dir, task_meta=effective_meta)
        metric_raw_scores[metric.name] = m_res.score
        w = weights.get(metric.name, 0.0)
        contribution = round(m_res.score * w, 2)
        metric_results[metric.name] = MetricEvaluationItem(
            score=m_res.score,
            weight=w,
            weighted_contribution=contribution,
            raw_value=m_res.raw_value,
            issues=m_res.issues,
        )
        logger.info(f"Metric [{metric.name:<19}]: {m_res.score:>5.1f}/100 (Trọng số: {w:.2f}) -> {contribution:>5.2f}đ")

    calc_result = calculate_weighted_score(metric_raw_scores, weights)
    report = EvaluationReport(
        run_id=run_id,
        task_id=resolved_task_id,
        total_score=calc_result["weighted_total_score"],
        weights=weights,
        metrics=metric_results,
    )

    output_report_file = run_dir / "metrics_report.json"
    with open(output_report_file, "w", encoding="utf-8") as f:
        json.dump(report.model_dump(), f, indent=2, ensure_ascii=False)
    logger.success(f"Đã lưu kết quả chấm điểm tổng thể tại: {output_report_file}")
    return report
