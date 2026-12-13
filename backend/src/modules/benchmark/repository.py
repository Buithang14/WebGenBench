"""SQLAlchemy 2.0 repository for `experiments` and batch matrix run scheduling."""

import json
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import joinedload, selectinload

from common.database import DatabaseSessionManager
from modules.benchmark.models import Experiment
from modules.run.models import Run


class ExperimentRepository:
    """Truy vấn chiến dịch và ma trận runs với selectinload/joinedload tránh N+1."""

    def __init__(self, db_manager: DatabaseSessionManager):
        self.db_manager = db_manager

    def list_experiments(self) -> List[Dict[str, Any]]:
        with self.db_manager.get_session() as session:
            stmt = (
                select(Experiment)
                .options(selectinload(Experiment.runs))
                .order_by(Experiment.created_at.desc())
            )
            exps = session.scalars(stmt).unique().all()
            items: List[Dict[str, Any]] = []
            for exp in exps:
                total = len(exp.runs)
                success_cnt = sum(1 for r in exp.runs if r.status == "SUCCESS")
                pending_cnt = sum(1 for r in exp.runs if r.status == "PENDING")
                failed_cnt = sum(1 for r in exp.runs if r.status in ("FAILED", "TIMEOUT", "ERROR"))
                items.append(
                    {
                        "id": exp.id,
                        "experiment_id": exp.name,
                        "description": exp.description,
                        "status": exp.status,
                        "total_runs": total,
                        "success_count": success_cnt,
                        "pending_count": pending_cnt,
                        "failed_count": failed_cnt,
                        "completion_percent": round(success_cnt / total * 100, 1) if total > 0 else 0.0,
                        "created_at": exp.created_at.isoformat() if exp.created_at else None,
                    }
                )
            return items

    def upsert_matrix(
        self,
        *,
        experiment_id: str,
        description: str,
        config_snapshot: Dict[str, Any],
        planned_records: List[Dict[str, Any]],
        overwrite: bool,
    ) -> Dict[str, int]:
        created_count = 0
        skipped_existing_count = 0
        overwritten_count = 0

        with self.db_manager.get_session() as session:
            exp_obj = session.scalars(select(Experiment).where(Experiment.name == experiment_id)).first()
            snapshot_str = json.dumps(config_snapshot, ensure_ascii=False, indent=2)

            if exp_obj is None:
                exp_obj = Experiment(
                    name=experiment_id,
                    description=description,
                    config_snapshot_json=snapshot_str,
                    status="PENDING",
                )
                session.add(exp_obj)
                session.flush()
            else:
                exp_obj.description = description
                exp_obj.config_snapshot_json = snapshot_str
                if overwrite:
                    exp_obj.status = "PENDING"
                    existing_exp_runs = session.scalars(
                        select(Run).where(Run.experiment_id == exp_obj.id)
                    ).all()
                    overwritten_count = len(existing_exp_runs)
                    for old_run in existing_exp_runs:
                        session.delete(old_run)
                    session.flush()

            exp_db_id = exp_obj.id
            planned_ids = [rec["run_id"] for rec in planned_records]
            existing_runs_map: Dict[str, Run] = {}
            if planned_ids:
                existing_rows = session.scalars(select(Run).where(Run.id.in_(planned_ids))).all()
                existing_runs_map = {r.id: r for r in existing_rows}

            for rec in planned_records:
                existing_run = existing_runs_map.get(rec["run_id"])
                if existing_run is not None:
                    if existing_run.experiment_id is None:
                        existing_run.experiment_id = exp_db_id
                    skipped_existing_count += 1
                    continue

                session.add(
                    Run(
                        id=rec["run_id"],
                        experiment_id=exp_db_id,
                        ide_name=rec["ide_name"],
                        agent_name=rec["agent_name"],
                        model_name=rec["model_name"],
                        ide_version=rec["ide_version"],
                        task_id=rec["task_id"],
                        prompt_condition=rec["prompt_condition"],
                        repetition_num=rec["repetition_num"],
                        prompt_used=rec["prompt_used"],
                        duration_seconds=0.0,
                        status="PENDING",
                        blind_code=rec["blind_code"],
                    )
                )
                created_count += 1
            session.flush()

        return {
            "experiment_db_id": exp_db_id,
            "created_count": created_count,
            "skipped_existing_count": skipped_existing_count,
            "overwritten_count": overwritten_count,
        }

    def get_experiment_and_runs(
        self,
        experiment_id: str,
        *,
        ide_filter: Optional[str] = None,
        task_filter: Optional[str] = None,
    ) -> tuple[Experiment, List[Run]]:
        with self.db_manager.get_session() as session:
            exp = session.scalars(select(Experiment).where(Experiment.name == experiment_id)).first()
            if exp is None:
                raise KeyError(
                    f"Không tìm thấy chiến dịch '{experiment_id}' trong CSDL SQLite. "
                    f"Hãy chạy lệnh 'python main.py generate-matrix --experiment-id {experiment_id}' trước."
                )

            stmt = select(Run).options(joinedload(Run.score)).where(Run.experiment_id == exp.id)
            if ide_filter:
                stmt = stmt.where(Run.ide_name == ide_filter.lower())
            if task_filter:
                stmt = stmt.where(Run.task_id == task_filter.upper())
            runs = session.scalars(stmt).unique().all()
            session.expunge_all()
            return exp, runs

    def get_all_runs_map(self) -> Dict[str, Run]:
        with self.db_manager.get_session() as session:
            runs = session.scalars(select(Run)).all()
            session.expunge_all()
            return {r.id: r for r in runs}

    def update_run_state(
        self,
        run_id: str,
        *,
        status: str,
        error_message: Optional[str] = None,
        duration_seconds: Optional[float] = None,
        start_time: Optional[str] = None,
    ) -> None:
        with self.db_manager.get_session() as session:
            run_obj = session.get(Run, run_id)
            if run_obj is not None:
                run_obj.status = status
                run_obj.error_message = error_message
                if duration_seconds is not None:
                    run_obj.duration_seconds = float(duration_seconds)
                if start_time is not None:
                    run_obj.start_time = start_time

    def refresh_experiment_status(self, experiment_id: str, forced_status: Optional[str] = None) -> None:
        with self.db_manager.get_session() as session:
            exp = session.scalars(select(Experiment).where(Experiment.name == experiment_id)).first()
            if exp is None:
                return
            if forced_status:
                exp.status = forced_status
                return
            runs = session.scalars(select(Run).where(Run.experiment_id == exp.id)).all()
            if runs and all(r.status == "SUCCESS" for r in runs):
                exp.status = "COMPLETED"
            elif any(r.status == "RUNNING" for r in runs):
                exp.status = "RUNNING"
            elif any(r.status == "SUCCESS" for r in runs):
                exp.status = "IN_PROGRESS"
            else:
                exp.status = "PENDING"
