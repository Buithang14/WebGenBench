"""Pure evaluation engine package."""

from engines.evaluator.accessibility import AccessibilityMetric, evaluate_accessibility_content
from engines.evaluator.agreement import (
    QUALITATIVE_CRITERIA,
    calculate_descriptive_stats,
    calculate_sample_consensus,
    classify_agreement_landis_koch,
    compute_agreement_from_records,
    compute_icc_2_1,
    compute_krippendorff_alpha,
    compute_weighted_cohens_kappa,
)
from engines.evaluator.artifact_collector import ArtifactCollector
from engines.evaluator.base import BaseMetric, MetricResult
from engines.evaluator.code_quality import CodeQualityMetric, evaluate_code_quality_sources
from engines.evaluator.design_similarity import DesignSimilarityMetric, evaluate_design_similarity_images
from engines.evaluator.html_validity import HTMLValidityMetric, evaluate_html_validity_content
from engines.evaluator.report_tables import (
    MASTER_DATASET_COLUMNS,
    REPORT_INDICATORS,
    build_table1_ide_comparison,
    build_table2_condition_comparison,
    build_table3_task_breakdown,
    build_table4_human_ratings_from_records,
    compute_summary_numbers,
    format_mean_sd,
    get_configured_ides,
)
from engines.evaluator.responsive import ResponsiveMetric, evaluate_responsive_data
from engines.evaluator.runtime_cleanliness import RuntimeCleanlinessMetric, evaluate_runtime_report_data
from engines.evaluator.scoring import (
    EvaluationReport,
    MetricEvaluationItem,
    calculate_weighted_score,
    evaluate_run_directory,
    load_weights_from_yaml,
)

__all__ = [
    "AccessibilityMetric",
    "ArtifactCollector",
    "BaseMetric",
    "CodeQualityMetric",
    "DesignSimilarityMetric",
    "EvaluationReport",
    "HTMLValidityMetric",
    "MASTER_DATASET_COLUMNS",
    "MetricEvaluationItem",
    "MetricResult",
    "QUALITATIVE_CRITERIA",
    "REPORT_INDICATORS",
    "ResponsiveMetric",
    "RuntimeCleanlinessMetric",
    "build_table1_ide_comparison",
    "build_table2_condition_comparison",
    "build_table3_task_breakdown",
    "build_table4_human_ratings_from_records",
    "calculate_descriptive_stats",
    "calculate_sample_consensus",
    "calculate_weighted_score",
    "classify_agreement_landis_koch",
    "compute_agreement_from_records",
    "compute_icc_2_1",
    "compute_krippendorff_alpha",
    "compute_summary_numbers",
    "compute_weighted_cohens_kappa",
    "evaluate_accessibility_content",
    "evaluate_code_quality_sources",
    "evaluate_design_similarity_images",
    "evaluate_html_validity_content",
    "evaluate_responsive_data",
    "evaluate_run_directory",
    "evaluate_runtime_report_data",
    "format_mean_sd",
    "get_configured_ides",
    "load_weights_from_yaml",
]
