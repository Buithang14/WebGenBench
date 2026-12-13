"""SQLAlchemy 2.0 repository for `runs`, `generated_projects`, and `screenshots`."""

import datetime
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy import delete, select
from sqlalchemy.orm import joinedload, selectinload

from common.config.paths import OUTPUTS_DIR, REPO_ROOT
from common.database import DatabaseSessionManager
from common.logging import logger
from modules.evaluation.models import AutomaticMetric, Score
from modules.prompt.models import Task
from modules.run.models import GeneratedProject, Run, Screenshot


class RunRepository:
    """Truy vấn và đồng bộ Runs bằng SQLAlchemy 2.0 với eager loading chống N+1."""

    def __init__(self, db_manager: DatabaseSessionManager, base_dir: Optional[Path] = None):
        self.db_manager = db_manager
        self.base_dir = Path(base_dir) if base_dir else REPO_ROOT

    def list_all_runs(self) -> List[Dict[str, Any]]:
        with self.db_manager.get_session() as session:
            stmt = (
                select(Run)
                .options(joinedload(Run.project), joinedload(Run.score))
                .order_by(Run.id)
            )
            runs = session.scalars(stmt).unique().all()
            return [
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
                for r in runs
            ]

    def get_run_full_trace(self, run_id: str) -> Dict[str, Any]:
        with self.db_manager.get_session() as session:
            stmt = (
                select(Run)
                .options(
                    joinedload(Run.task),
                    joinedload(Run.project),
                    joinedload(Run.score),
                    selectinload(Run.screenshots),
                    selectinload(Run.automatic_metrics),
                    selectinload(Run.human_ratings),
                )
                .where(Run.id == run_id)
            )
            run = session.scalars(stmt).first()
            if run is None:
                raise KeyError(f"Không tìm thấy lượt chạy '{run_id}' trong CSDL!")

            run_dict = {
                "id": run.id,
                "experiment_id": run.experiment_id,
                "ide_name": run.ide_name,
                "agent_name": run.agent_name,
                "model_name": run.model_name,
                "ide_version": run.ide_version,
                "task_id": run.task_id,
                "prompt_condition": run.prompt_condition,
                "repetition_num": run.repetition_num,
                "prompt_used": run.prompt_used,
                "start_time": run.start_time,
                "duration_seconds": run.duration_seconds,
                "status": run.status,
                "error_message": run.error_message,
                "blind_code": run.blind_code,
            }

            proj_dict: Dict[str, Any] = {}
            if run.project:
                proj_dict = {
                    "folder_path": run.project.folder_path,
                    "entry_html_file": run.project.entry_html_file,
                    "file_count": run.project.file_count,
                    "total_lines_of_code": run.project.total_lines_of_code,
                    "sha256_hash": run.project.sha256_hash,
                    "files": json.loads(run.project.files_json) if run.project.files_json else [],
                }

            screenshots_list = [
                {
                    "viewport_width": sc.viewport_width,
                    "image_path": sc.image_path,
                    "has_horizontal_overflow": sc.has_horizontal_overflow,
                    "layout_audit": json.loads(sc.layout_audit_json) if sc.layout_audit_json else {},
                }
                for sc in run.screenshots
            ]

            metrics_dict = {
                am.metric_name: {
                    "raw_score": am.raw_score,
                    "raw_value": json.loads(am.raw_value_json) if am.raw_value_json else {},
                    "issues": json.loads(am.issues_json) if am.issues_json else [],
                }
                for am in run.automatic_metrics
            }

            score_dict: Dict[str, Any] = {}
            if run.score:
                score_dict = {
                    "html_validity_score": run.score.html_validity_score,
                    "accessibility_score": run.score.accessibility_score,
                    "responsive_score": run.score.responsive_score,
                    "design_similarity_score": run.score.design_similarity_score,
                    "code_quality_score": run.score.code_quality_score,
                    "runtime_cleanliness_score": run.score.runtime_cleanliness_score,
                    "weighted_total_score": run.score.weighted_total_score,
                    "weights_snapshot": (
                        json.loads(run.score.weights_snapshot_json) if run.score.weights_snapshot_json else {}
                    ),
                    "updated_at": run.score.updated_at.isoformat() if run.score.updated_at else None,
                }

            ratings_list = [
                {
                    "rater_id": hr.rater_id,
                    "blind_code": hr.blind_code,
                    "layout_score": hr.layout_score,
                    "aesthetics_score": hr.aesthetics_score,
                    "readability_score": hr.readability_score,
                    "completeness_score": hr.completeness_score,
                    "average_rating": hr.average_rating,
                    "comment": hr.comment,
                    "rated_at": hr.rated_at.isoformat() if hr.rated_at else None,
                }
                for hr in run.human_ratings
            ]

            task_dict: Dict[str, Any] = {}
            if run.task:
                task_dict = {
                    "task_id": run.task.task_id,
                    "name": run.task.name,
                    "title_vi": run.task.title_vi,
                    "prompt_file": run.task.prompt_file,
                    "reference_image": run.task.reference_image,
                    "expected_files": json.loads(run.task.expected_files_json or "[]"),
                    "ui_requirements": json.loads(run.task.ui_requirements_json or "[]"),
                    "technical_requirements": json.loads(run.task.technical_requirements_json or "[]"),
                }

            return {
                "run": run_dict,
                "task": task_dict,
                "project": proj_dict,
                "screenshots": screenshots_list,
                "automatic_metrics": metrics_dict,
                "score": score_dict,
                "human_ratings": ratings_list,
            }

    def sync_run_from_disk(
        self,
        run_id: str,
        experiment_id: Optional[int] = None,
        base_outputs_dir: Optional[Path] = None,
    ) -> Dict[str, Any]:
        outputs_dir = Path(base_outputs_dir) if base_outputs_dir else (self.base_dir / "outputs" or OUTPUTS_DIR)
        run_dir = (outputs_dir / run_id).resolve()

        if not run_dir.exists():
            raise FileNotFoundError(f"Không tìm thấy thư mục của lượt chạy: {run_dir}")

        meta_file = run_dir / "run_metadata.json"
        if not meta_file.exists():
            raise FileNotFoundError(f"Không tìm thấy file run_metadata.json trong: {run_dir}")

        run_meta: Dict[str, Any] = json.loads(meta_file.read_text(encoding="utf-8"))

        render_report: Optional[Dict[str, Any]] = None
        render_file = run_dir / "render_report.json"
        if render_file.exists():
            try:
                render_report = json.loads(render_file.read_text(encoding="utf-8"))
            except Exception as exc:
                logger.warning(f"Lỗi khi đọc render_report.json của {run_id}: {exc}")

        metrics_report: Optional[Dict[str, Any]] = None
        metrics_file = run_dir / "metrics_report.json"
        if metrics_file.exists():
            try:
                metrics_report = json.loads(metrics_file.read_text(encoding="utf-8"))
            except Exception as exc:
                logger.warning(f"Lỗi khi đọc metrics_report.json của {run_id}: {exc}")

        with self.db_manager.get_session() as session:
            task_id = run_meta.get("task_id", "T01")
            task_obj = session.get(Task, task_id)
            if task_obj is None:
                try:
                    from modules.prompt.service import PromptService

                    PromptService(self.db_manager, base_dir=self.base_dir).sync_task_from_disk(
                        task_id, session=session
                    )
                except Exception as exc:
                    logger.warning(f"Không thể tự động sync task '{task_id}': {exc}")

            run_obj = session.get(Run, run_id)
            blind_code = run_meta.get("blind_code") or f"Sample_{run_id}"

            if run_obj is None:
                run_obj = Run(
                    id=run_id,
                    experiment_id=experiment_id,
                    ide_name=run_meta.get("ide", "unknown"),
                    agent_name=run_meta.get("agent"),
                    model_name=run_meta.get("model", "auto"),
                    ide_version=run_meta.get("ide_version"),
                    task_id=task_id,
                    prompt_condition=run_meta.get("condition", "text_only"),
                    repetition_num=run_meta.get("repetition_num", 1),
                    prompt_used=run_meta.get("prompt", ""),
                    start_time=run_meta.get("start_time"),
                    duration_seconds=float(run_meta.get("duration_seconds", 0.0)),
                    status=run_meta.get("status", "UNKNOWN"),
                    error_message=run_meta.get("error_message"),
                    blind_code=blind_code,
                )
                session.add(run_obj)
            else:
                run_obj.ide_name = run_meta.get("ide", run_obj.ide_name)
                run_obj.agent_name = run_meta.get("agent", run_obj.agent_name)
                run_obj.model_name = run_meta.get("model", run_obj.model_name)
                if run_meta.get("ide_version"):
                    run_obj.ide_version = run_meta.get("ide_version")
                run_obj.task_id = task_id
                run_obj.prompt_condition = run_meta.get("condition", run_obj.prompt_condition)
                run_obj.prompt_used = run_meta.get("prompt", run_obj.prompt_used)
                if run_meta.get("start_time"):
                    run_obj.start_time = run_meta.get("start_time")
                run_obj.duration_seconds = float(run_meta.get("duration_seconds", run_obj.duration_seconds))
                run_obj.status = run_meta.get("status", run_obj.status)
                run_obj.error_message = run_meta.get("error_message", run_obj.error_message)
                if experiment_id is not None:
                    run_obj.experiment_id = experiment_id

            session.flush()

            project_dir = run_dir / "project"
            files_list = run_meta.get("files", [])
            proj_obj = session.scalars(select(GeneratedProject).where(GeneratedProject.run_id == run_id)).first()
            if proj_obj is None:
                proj_obj = GeneratedProject(
                    run_id=run_id,
                    folder_path=str(project_dir.as_posix()),
                    entry_html_file=run_meta.get("entry_html", "index.html"),
                    file_count=len(files_list),
                    total_lines_of_code=int(run_meta.get("total_loc", 0)),
                    sha256_hash=run_meta.get("sha256_hash", ""),
                    files_json=json.dumps(files_list, ensure_ascii=False),
                )
                session.add(proj_obj)
            else:
                proj_obj.folder_path = str(project_dir.as_posix())
                proj_obj.entry_html_file = run_meta.get("entry_html", "index.html")
                proj_obj.file_count = len(files_list)
                proj_obj.total_lines_of_code = int(run_meta.get("total_loc", 0))
                proj_obj.sha256_hash = run_meta.get("sha256_hash", "")
                proj_obj.files_json = json.dumps(files_list, ensure_ascii=False)

            if render_report and "screenshots" in render_report:
                session.execute(delete(Screenshot).where(Screenshot.run_id == run_id))
                dom_metrics = render_report.get("dom_metrics", {})
                for vp_str, img_path in render_report["screenshots"].items():
                    try:
                        vp_int = int(vp_str)
                    except ValueError:
                        vp_int = 0
                    vp_dom = dom_metrics.get(vp_str, {})
                    overflow = bool(vp_dom.get("has_horizontal_overflow", False))
                    layout_audit_data = {
                        "layout_issues": vp_dom.get("layout_issues", []),
                        "contrast_issues": vp_dom.get("contrast_issues", []),
                        "main_card_bbox": vp_dom.get("main_card_bbox"),
                    }
                    session.add(
                        Screenshot(
                            run_id=run_id,
                            viewport_width=vp_int,
                            image_path=str(img_path),
                            has_horizontal_overflow=overflow,
                            layout_audit_json=json.dumps(layout_audit_data, ensure_ascii=False),
                        )
                    )

            if metrics_report and "metrics" in metrics_report:
                session.execute(delete(AutomaticMetric).where(AutomaticMetric.run_id == run_id))
                metrics_data = metrics_report["metrics"]

                for m_name, m_info in metrics_data.items():
                    session.add(
                        AutomaticMetric(
                            run_id=run_id,
                            metric_name=m_name,
                            raw_score=float(m_info.get("score", 0.0)),
                            raw_value_json=json.dumps(m_info.get("raw_value", {}), ensure_ascii=False),
                            issues_json=json.dumps(m_info.get("issues", []), ensure_ascii=False),
                        )
                    )

                score_obj = session.scalars(select(Score).where(Score.run_id == run_id)).first()
                weights_dict = metrics_report.get("weights", {})
                total_sc = float(metrics_report.get("total_score", 0.0))

                if score_obj is None:
                    score_obj = Score(
                        run_id=run_id,
                        html_validity_score=float(metrics_data.get("html_validity", {}).get("score", 0.0)),
                        accessibility_score=float(metrics_data.get("accessibility", {}).get("score", 0.0)),
                        responsive_score=float(metrics_data.get("responsive", {}).get("score", 0.0)),
                        design_similarity_score=float(metrics_data.get("design_similarity", {}).get("score", 0.0)),
                        code_quality_score=float(metrics_data.get("code_quality", {}).get("score", 0.0)),
                        runtime_cleanliness_score=float(
                            metrics_data.get("runtime_cleanliness", {}).get("score", 0.0)
                        ),
                        weighted_total_score=total_sc,
                        weights_snapshot_json=json.dumps(weights_dict, ensure_ascii=False),
                        updated_at=datetime.datetime.now(),
                    )
                    session.add(score_obj)
                else:
                    score_obj.html_validity_score = float(metrics_data.get("html_validity", {}).get("score", 0.0))
                    score_obj.accessibility_score = float(metrics_data.get("accessibility", {}).get("score", 0.0))
                    score_obj.responsive_score = float(metrics_data.get("responsive", {}).get("score", 0.0))
                    score_obj.design_similarity_score = float(
                        metrics_data.get("design_similarity", {}).get("score", 0.0)
                    )
                    score_obj.code_quality_score = float(metrics_data.get("code_quality", {}).get("score", 0.0))
                    score_obj.runtime_cleanliness_score = float(
                        metrics_data.get("runtime_cleanliness", {}).get("score", 0.0)
                    )
                    score_obj.weighted_total_score = total_sc
                    score_obj.weights_snapshot_json = json.dumps(weights_dict, ensure_ascii=False)
                    score_obj.updated_at = datetime.datetime.now()

        logger.info(f"Đã đồng bộ thành công lượt chạy '{run_id}' vào SQLite.")
        return {"run_id": run_id, "status": "SYNCED"}
