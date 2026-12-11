"""SQLAlchemy 2.0 repository for the `tasks` table."""

import json
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from common.database import DatabaseSessionManager
from modules.prompt.models import Task
from modules.prompt.schemas import TaskData


class TaskRepository:
    """Truy vấn bảng tasks bằng SQLAlchemy 2.0 (tránh N+1 query khi đếm runs)."""

    def __init__(self, db_manager: DatabaseSessionManager):
        self.db_manager = db_manager

    @staticmethod
    def _serialize_row(task: Task, runs_count: int) -> Dict[str, Any]:
        return {
            "task_id": task.task_id,
            "name": task.name,
            "title_vi": task.title_vi,
            "prompt_file": task.prompt_file,
            "prompt_text": task.prompt_text,
            "reference_image": task.reference_image,
            "expected_files": json.loads(task.expected_files_json or "[]"),
            "ui_requirements": json.loads(task.ui_requirements_json or "[]"),
            "technical_requirements": json.loads(task.technical_requirements_json or "[]"),
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "runs_count": int(runs_count or 0),
        }

    def upsert_from_task_data(
        self,
        task_data: TaskData,
        session: Optional[Session] = None,
    ) -> Dict[str, Any]:
        meta = task_data.meta
        prompt_text = task_data.prompt_text

        def _do_upsert(s: Session) -> Dict[str, Any]:
            task_obj = s.get(Task, meta.task_id)
            expected_json = json.dumps(meta.expected_files, ensure_ascii=False)
            ui_json = json.dumps(meta.ui_requirements, ensure_ascii=False)
            tech_json = json.dumps(meta.technical_requirements, ensure_ascii=False)
            if task_obj is None:
                task_obj = Task(
                    task_id=meta.task_id,
                    name=meta.name,
                    title_vi=meta.title_vi,
                    prompt_file=meta.prompt_file,
                    prompt_text=prompt_text,
                    reference_image=meta.reference_image,
                    expected_files_json=expected_json,
                    ui_requirements_json=ui_json,
                    technical_requirements_json=tech_json,
                )
                s.add(task_obj)
            else:
                task_obj.name = meta.name
                task_obj.title_vi = meta.title_vi
                task_obj.prompt_file = meta.prompt_file
                task_obj.prompt_text = prompt_text
                task_obj.reference_image = meta.reference_image
                task_obj.expected_files_json = expected_json
                task_obj.ui_requirements_json = ui_json
                task_obj.technical_requirements_json = tech_json
            s.flush()
            return {"task_id": meta.task_id, "name": meta.name, "status": "SYNCED"}

        if session is not None:
            return _do_upsert(session)
        with self.db_manager.get_session() as own_session:
            return _do_upsert(own_session)

    def save_fields(
        self,
        *,
        task_id: str,
        name: str,
        title_vi: str,
        prompt_file: str,
        prompt_text: str,
        reference_image: str,
        expected_files: List[str],
        ui_requirements: List[str],
        technical_requirements: List[str],
    ) -> Dict[str, Any]:
        with self.db_manager.get_session() as session:
            task_obj = session.get(Task, task_id)
            expected_json = json.dumps(expected_files, ensure_ascii=False)
            ui_json = json.dumps(ui_requirements, ensure_ascii=False)
            tech_json = json.dumps(technical_requirements, ensure_ascii=False)
            if task_obj is None:
                task_obj = Task(
                    task_id=task_id,
                    name=name,
                    title_vi=title_vi,
                    prompt_file=prompt_file,
                    prompt_text=prompt_text,
                    reference_image=reference_image,
                    expected_files_json=expected_json,
                    ui_requirements_json=ui_json,
                    technical_requirements_json=tech_json,
                )
                session.add(task_obj)
            else:
                task_obj.name = name
                task_obj.title_vi = title_vi
                task_obj.prompt_file = prompt_file
                task_obj.prompt_text = prompt_text
                task_obj.reference_image = reference_image
                task_obj.expected_files_json = expected_json
                task_obj.ui_requirements_json = ui_json
                task_obj.technical_requirements_json = tech_json
        return {"task_id": task_id, "name": name, "status": "SAVED"}

    def get_by_id(self, task_id: str) -> Optional[Dict[str, Any]]:
        from modules.run.models import Run

        with self.db_manager.get_session() as session:
            stmt = (
                select(Task, func.count(Run.id))
                .outerjoin(Run, Run.task_id == Task.task_id)
                .where(Task.task_id == task_id)
                .group_by(Task.task_id)
            )
            row = session.execute(stmt).first()
            if row is None:
                return None
            return self._serialize_row(row[0], row[1])

    def list_all(self) -> List[Dict[str, Any]]:
        from modules.run.models import Run

        with self.db_manager.get_session() as session:
            stmt = (
                select(Task, func.count(Run.id))
                .outerjoin(Run, Run.task_id == Task.task_id)
                .group_by(Task.task_id)
                .order_by(Task.task_id)
            )
            rows = session.execute(stmt).all()
            return [self._serialize_row(task_obj, run_count) for task_obj, run_count in rows]
