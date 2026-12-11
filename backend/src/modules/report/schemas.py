"""Pydantic v2 schemas for Overview & Scientific Analytics Reports."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class OverviewKPIs(BaseModel):
    total_runs: int
    avg_score: float
    successful_runs: int
    success_rate: float
    total_loc: int


class OverviewResponse(BaseModel):
    kpis: OverviewKPIs
    runs: List[Dict[str, Any]]
    radar_series: List[Dict[str, Any]]
    weights: Dict[str, float]
    tools: Dict[str, Any]


class AnalyticsReportResponse(BaseModel):
    experiment_id: str
    success_run_count: int
    table1_ide_comparison: List[Dict[str, Any]]
    table2_condition_comparison: List[Dict[str, Any]]
    table3_task_breakdown: List[Dict[str, Any]]
    table4_human_ratings: List[Dict[str, Any]]
    table4_inter_rater_agreement: List[Dict[str, Any]]
    agreement_summary: Dict[str, Any]
    master_dataset: List[Dict[str, Any]]


class HealthStatus(BaseModel):
    status: str = "ok"
    app: Optional[str] = None
