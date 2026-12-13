"""SQLAlchemy 2.0 repository for Overview KPIs, Master Dataset & Human Rating report queries."""

from typing import Any, Dict, List, Optional

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import joinedload, selectinload

from common.database import DatabaseSessionManager
from engines.evaluator.report_tables import MASTER_DATASET_COLUMNS, get_configured_ides
from modules.benchmark.models import Experiment
from modules.evaluation.models import HumanRating
from modules.prompt.models import Task
from modules.run.models import Run


class ReportRepository:
    """Truy vấn tổng hợp cho Overview & 4 bảng báo cáo khoa học (eager loading chống N+1)."""

    def __init__(self, db_manager: DatabaseSessionManager):
        self.db_manager = db_manager

    def list_experiment_names(self) -> List[str]:
        with self.db_manager.get_session() as session:
            exps = session.scalars(select(Experiment).order_by(Experiment.id.asc())).all()
            return [e.name for e in exps]

    def load_overview_runs(self) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        with self.db_manager.get_session() as session:
            stmt = (
                select(Run)
                .options(
                    joinedload(Run.project),
                    joinedload(Run.score),
                    selectinload(Run.automatic_metrics),
                )
                .order_by(Run.id)
            )
            runs = session.scalars(stmt).unique().all()

            summaries: List[Dict[str, Any]] = []
            radar_series: List[Dict[str, Any]] = []

            for idx, r in enumerate(runs):
                summaries.append(
                    {
                        "run_id": r.id,
                        "ide_name": r.ide_name,
                        "task_id": r.task_id,
                        "prompt_condition": r.prompt_condition,
                        "status": r.status,
                        "duration_seconds": r.duration_seconds,
                        "total_loc": r.project.total_lines_of_code if r.project else 0,
                        "weighted_total_score": r.score.weighted_total_score if r.score else None,
                        "start_time": r.start_time,
                    }
                )
                if idx < 4:
                    am_map = {am.metric_name: float(am.raw_score) for am in r.automatic_metrics}
                    radar_series.append(
                        {
                            "run_id": r.id,
                            "ide_name": r.ide_name,
                            "values": {
                                "html_validity": am_map.get("html_validity", 0.0),
                                "accessibility": am_map.get("accessibility", 0.0),
                                "responsive": am_map.get("responsive", 0.0),
                                "design_similarity": am_map.get("design_similarity", 0.0),
                                "code_quality": am_map.get("code_quality", 0.0),
                                "runtime_cleanliness": am_map.get("runtime_cleanliness", 0.0),
                            },
                        }
                    )

            return summaries, radar_series

    def load_master_dataset(
        self,
        *,
        experiment_id: Optional[str] = None,
        success_only: bool = True,
    ) -> pd.DataFrame:
        ide_label_map = dict(get_configured_ides())

        with self.db_manager.get_session() as session:
            stmt = select(Run).options(
                joinedload(Run.experiment),
                joinedload(Run.task),
                joinedload(Run.project),
                joinedload(Run.score),
                selectinload(Run.automatic_metrics),
            )
            if experiment_id and experiment_id.upper() != "ALL":
                exp = session.scalars(select(Experiment).where(Experiment.name == experiment_id)).first()
                if exp is None:
                    return pd.DataFrame(columns=MASTER_DATASET_COLUMNS)
                stmt = stmt.where(Run.experiment_id == exp.id)

            if success_only:
                stmt = stmt.where(Run.status == "SUCCESS")

            stmt = stmt.order_by(
                Run.ide_name.asc(),
                Run.task_id.asc(),
                Run.prompt_condition.asc(),
                Run.repetition_num.asc(),
            )
            runs = session.scalars(stmt).unique().all()

            records: List[Dict[str, Any]] = []
            for r in runs:
                am_map = {am.metric_name: float(am.raw_score) for am in r.automatic_metrics}
                if r.score is not None:
                    html_s = float(r.score.html_validity_score)
                    a11y_s = float(r.score.accessibility_score)
                    resp_s = float(r.score.responsive_score)
                    des_s = float(r.score.design_similarity_score)
                    code_s = float(r.score.code_quality_score)
                    run_s = float(r.score.runtime_cleanliness_score)
                    tot_s = float(r.score.weighted_total_score)
                else:
                    html_s = am_map.get("html_validity", 0.0)
                    a11y_s = am_map.get("accessibility", 0.0)
                    resp_s = am_map.get("responsive", 0.0)
                    des_s = am_map.get("design_similarity", 0.0)
                    code_s = am_map.get("code_quality", 0.0)
                    run_s = am_map.get("runtime_cleanliness", 0.0)
                    tot_s = 0.0

                ide_key = (r.ide_name or "").lower()
                records.append(
                    {
                        "run_id": r.id,
                        "experiment_name": r.experiment.name if r.experiment else "standalone",
                        "ide_name": ide_key,
                        "ide_label": ide_label_map.get(ide_key, ide_key.upper()),
                        "agent_name": r.agent_name or "",
                        "model_name": r.model_name or "",
                        "ide_version": r.ide_version or "",
                        "task_id": r.task_id,
                        "task_name": r.task.name if r.task else r.task_id,
                        "prompt_condition": r.prompt_condition,
                        "repetition_num": r.repetition_num or 1,
                        "blind_code": r.blind_code or "",
                        "status": r.status,
                        "duration_seconds": round(float(r.duration_seconds or 0.0), 2),
                        "total_loc": int(r.project.total_lines_of_code) if r.project else 0,
                        "file_count": int(r.project.file_count) if r.project else 0,
                        "html_validity_score": round(html_s, 2),
                        "accessibility_score": round(a11y_s, 2),
                        "responsive_score": round(resp_s, 2),
                        "design_similarity_score": round(des_s, 2),
                        "code_quality_score": round(code_s, 2),
                        "runtime_cleanliness_score": round(run_s, 2),
                        "weighted_total_score": round(tot_s, 2),
                        "start_time": r.start_time or "",
                    }
                )

        return pd.DataFrame(records, columns=MASTER_DATASET_COLUMNS)

    def load_task_name_map(self) -> Dict[str, str]:
        with self.db_manager.get_session() as session:
            tasks = session.scalars(select(Task).order_by(Task.task_id.asc())).all()
            return {t.task_id: (t.title_vi or t.name or t.task_id) for t in tasks}

    def load_human_rating_rows(self, experiment_id: Optional[str] = None) -> List[Dict[str, Any]]:
        ide_labels = dict(get_configured_ides())
        with self.db_manager.get_session() as session:
            stmt = select(HumanRating, Run).join(Run, HumanRating.run_id == Run.id)
            if experiment_id and experiment_id.upper() != "ALL":
                exp = session.scalars(select(Experiment).where(Experiment.name == experiment_id)).first()
                if exp is None:
                    return []
                stmt = stmt.where(Run.experiment_id == exp.id)

            joined = session.execute(stmt).all()
            rows: List[Dict[str, Any]] = []
            for hr, run in joined:
                ide_key = (run.ide_name or "").lower()
                rows.append(
                    {
                        "run_id": run.id,
                        "blind_code": hr.blind_code or run.blind_code or "",
                        "ide_name": ide_key,
                        "ide_label": ide_labels.get(ide_key, ide_key.upper()),
                        "rater_id": hr.rater_id,
                        "layout_score": float(hr.layout_score),
                        "aesthetics_score": float(hr.aesthetics_score),
                        "readability_score": float(hr.readability_score),
                        "completeness_score": float(hr.completeness_score),
                        "average_rating": float(hr.average_rating),
                    }
                )
            return rows
