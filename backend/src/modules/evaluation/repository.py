"""SQLAlchemy 2.0 repository for scores, metrics, blind codes & human ratings."""

import datetime
import json
import random
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import joinedload, selectinload

from common.config.paths import OUTPUTS_DIR
from common.database import DatabaseSessionManager
from common.logging import logger
from engines.evaluator.scoring import calculate_weighted_score
from modules.evaluation.models import HumanRating, Score
from modules.run.models import Run


class EvaluationRepository:
    """Truy vấn điểm số, mã ẩn danh và đánh giá chuyên gia bằng SQLAlchemy 2.0 (tránh N+1)."""

    def __init__(self, db_manager: DatabaseSessionManager):
        self.db_manager = db_manager

    def list_runs_metric_snapshots(self) -> List[Dict[str, Any]]:
        with self.db_manager.get_session() as session:
            stmt = (
                select(Run)
                .options(joinedload(Run.score), selectinload(Run.automatic_metrics))
                .order_by(Run.id)
            )
            runs = session.scalars(stmt).unique().all()
            snapshots: List[Dict[str, Any]] = []
            for r in runs:
                metrics_map = {am.metric_name: am.raw_score for am in r.automatic_metrics}
                snapshots.append(
                    {
                        "run_id": r.id,
                        "ide_name": r.ide_name,
                        "task_id": r.task_id,
                        "current_total": float(r.score.weighted_total_score) if r.score else 0.0,
                        "raw_scores": {
                            "html_validity": float(metrics_map.get("html_validity", 0.0)),
                            "accessibility": float(metrics_map.get("accessibility", 0.0)),
                            "responsive": float(metrics_map.get("responsive", 0.0)),
                            "design_similarity": float(metrics_map.get("design_similarity", 0.0)),
                            "code_quality": float(metrics_map.get("code_quality", 0.0)),
                            "runtime_cleanliness": float(metrics_map.get("runtime_cleanliness", 0.0)),
                        },
                    }
                )
            return snapshots

    def recalculate_all_scores(
        self,
        weights: Dict[str, float],
        base_outputs_dir: Optional[Path] = None,
    ) -> int:
        outputs_dir = Path(base_outputs_dir) if base_outputs_dir else OUTPUTS_DIR
        updated_count = 0

        with self.db_manager.get_session() as session:
            stmt = (
                select(Run)
                .options(selectinload(Run.automatic_metrics), joinedload(Run.score))
                .order_by(Run.id)
            )
            runs = session.scalars(stmt).unique().all()
            for r in runs:
                if not r.automatic_metrics:
                    continue
                metric_scores = {am.metric_name: am.raw_score for am in r.automatic_metrics}
                calc_result = calculate_weighted_score(metric_scores, weights=weights)
                new_total = calc_result["weighted_total_score"]
                contributions = calc_result["contributions"]

                score_obj = r.score
                if score_obj is None:
                    score_obj = Score(
                        run_id=r.id,
                        html_validity_score=metric_scores.get("html_validity", 0.0),
                        accessibility_score=metric_scores.get("accessibility", 0.0),
                        responsive_score=metric_scores.get("responsive", 0.0),
                        design_similarity_score=metric_scores.get("design_similarity", 0.0),
                        code_quality_score=metric_scores.get("code_quality", 0.0),
                        runtime_cleanliness_score=metric_scores.get("runtime_cleanliness", 0.0),
                        weighted_total_score=new_total,
                        weights_snapshot_json=json.dumps(weights, ensure_ascii=False),
                        updated_at=datetime.datetime.now(),
                    )
                    session.add(score_obj)
                else:
                    score_obj.html_validity_score = metric_scores.get("html_validity", 0.0)
                    score_obj.accessibility_score = metric_scores.get("accessibility", 0.0)
                    score_obj.responsive_score = metric_scores.get("responsive", 0.0)
                    score_obj.design_similarity_score = metric_scores.get("design_similarity", 0.0)
                    score_obj.code_quality_score = metric_scores.get("code_quality", 0.0)
                    score_obj.runtime_cleanliness_score = metric_scores.get("runtime_cleanliness", 0.0)
                    score_obj.weighted_total_score = new_total
                    score_obj.weights_snapshot_json = json.dumps(weights, ensure_ascii=False)
                    score_obj.updated_at = datetime.datetime.now()

                report_file = outputs_dir / r.id / "metrics_report.json"
                if report_file.exists():
                    try:
                        report_data = json.loads(report_file.read_text(encoding="utf-8"))
                        report_data["total_score"] = new_total
                        report_data["weights"] = weights
                        for m_key, m_val in report_data.get("metrics", {}).items():
                            if m_key in weights:
                                m_val["weight"] = weights[m_key]
                                m_val["weighted_contribution"] = contributions.get(
                                    m_key, round(m_val.get("score", 0.0) * weights[m_key], 2)
                                )
                        report_file.write_text(
                            json.dumps(report_data, indent=2, ensure_ascii=False),
                            encoding="utf-8",
                        )
                    except Exception as exc:
                        logger.warning(f"Lỗi khi cập nhật metrics_report.json cho {r.id}: {exc}")

                updated_count += 1
                logger.info(f"Đã tính lại điểm cho [{r.id}]: Điểm mới = {new_total:.2f}/100.00")

        logger.success(f"Hoàn tất tính lại điểm cho {updated_count} lượt chạy với trọng số mới!")
        return updated_count

    def ensure_blind_codes_assigned(self, seed: int = 42) -> int:
        updated_count = 0
        with self.db_manager.get_session() as session:
            runs = session.scalars(select(Run).order_by(Run.id.asc())).all()
            existing_codes = {r.blind_code for r in runs if r.blind_code}
            missing_runs = [r for r in runs if not r.blind_code]

            if missing_runs:
                next_num = 1
                new_codes: List[str] = []
                while len(new_codes) < len(missing_runs):
                    candidate = f"Sample #{next_num:03d}"
                    if candidate not in existing_codes:
                        new_codes.append(candidate)
                        existing_codes.add(candidate)
                    next_num += 1

                rng = random.Random(seed)
                rng.shuffle(new_codes)
                for run_obj, code in zip(missing_runs, new_codes):
                    run_obj.blind_code = code
                    updated_count += 1

        if updated_count > 0:
            logger.info(f"Đã gán mã ẩn danh mới cho {updated_count} lượt chạy.")
        return updated_count

    def list_blind_samples(self, seed: int = 42) -> List[Dict[str, Any]]:
        self.ensure_blind_codes_assigned(seed=seed)
        with self.db_manager.get_session() as session:
            stmt = select(Run).options(joinedload(Run.project)).order_by(Run.blind_code.asc())
            runs = session.scalars(stmt).unique().all()
            return [
                {
                    "blind_code": r.blind_code or r.id,
                    "task_id": r.task_id,
                    "status": r.status,
                    "has_project": r.project is not None,
                }
                for r in runs
            ]

    def get_blind_sample_by_code(self, blind_code: str) -> Optional[Dict[str, Any]]:
        with self.db_manager.get_session() as session:
            stmt = (
                select(Run)
                .options(selectinload(Run.screenshots), selectinload(Run.human_ratings))
                .where(Run.blind_code == blind_code)
            )
            run_obj = session.scalars(stmt).first()
            if run_obj is None:
                return None

            return {
                "blind_code": blind_code,
                "task_id": run_obj.task_id,
                "screenshots": [
                    {
                        "viewport_width": sc.viewport_width,
                        "image_path": sc.image_path,
                    }
                    for sc in run_obj.screenshots
                ],
                "human_ratings": [
                    {
                        "rater_id": hr.rater_id,
                        "blind_code": hr.blind_code or blind_code,
                        "layout_score": hr.layout_score,
                        "aesthetics_score": hr.aesthetics_score,
                        "readability_score": hr.readability_score,
                        "completeness_score": hr.completeness_score,
                        "average_rating": hr.average_rating,
                        "comment": hr.comment,
                        "rated_at": hr.rated_at.isoformat() if hr.rated_at else None,
                    }
                    for hr in run_obj.human_ratings
                ],
            }

    def add_rating_by_blind_code(
        self,
        *,
        blind_code: str,
        rater_id: str,
        layout_score: int,
        aesthetics_score: int,
        readability_score: int,
        completeness_score: int,
        average_rating: float,
        comment: Optional[str],
    ) -> Optional[Dict[str, Any]]:
        with self.db_manager.get_session() as session:
            run_obj = session.scalars(select(Run).where(Run.blind_code == blind_code)).first()
            if run_obj is None:
                return None
            session.add(
                HumanRating(
                    run_id=run_obj.id,
                    blind_code=blind_code,
                    rater_id=rater_id,
                    layout_score=layout_score,
                    aesthetics_score=aesthetics_score,
                    readability_score=readability_score,
                    completeness_score=completeness_score,
                    average_rating=average_rating,
                    comment=comment,
                    rated_at=datetime.datetime.now(),
                )
            )
        return {
            "status": "SAVED",
            "blind_code": blind_code,
            "rater_id": rater_id,
            "average_rating": average_rating,
        }

    def list_human_rating_records(self) -> List[Dict[str, Any]]:
        with self.db_manager.get_session() as session:
            ratings = session.scalars(select(HumanRating).order_by(HumanRating.id)).all()
            return [
                {
                    "run_id": r.run_id,
                    "blind_code": r.blind_code or r.run_id,
                    "rater_id": r.rater_id,
                    "layout_score": r.layout_score,
                    "aesthetics_score": r.aesthetics_score,
                    "readability_score": r.readability_score,
                    "completeness_score": r.completeness_score,
                    "average_rating": r.average_rating,
                    "comment": r.comment,
                }
                for r in ratings
            ]

    def reveal_identity(self, blind_code: str) -> Optional[Dict[str, Any]]:
        with self.db_manager.get_session() as session:
            stmt = select(Run).options(joinedload(Run.score)).where(Run.blind_code == blind_code)
            run_obj = session.scalars(stmt).first()
            if run_obj is None:
                return None
            return {
                "blind_code": run_obj.blind_code,
                "run_id": run_obj.id,
                "ide_name": run_obj.ide_name,
                "agent_name": run_obj.agent_name,
                "prompt_condition": run_obj.prompt_condition,
                "task_id": run_obj.task_id,
                "total_score": run_obj.score.weighted_total_score if run_obj.score else None,
            }
