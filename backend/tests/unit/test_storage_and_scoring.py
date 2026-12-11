"""Unit tests for SQLite 8-table schema, PRAGMAs (WAL + FK), Repositories & Dynamic Scoring."""

import json
import shutil
from pathlib import Path

import pytest
from sqlalchemy import inspect, text

from common.database import DatabaseSessionManager
from modules.evaluation import EvaluationService
from modules.prompt import PromptService, TaskRepository
from modules.run import RunRepository, RunService


def test_db_initialization_and_sqlite_pragmas(tmp_path: Path) -> None:
    test_db = tmp_path / "test_pragmas.db"
    manager = DatabaseSessionManager(db_path=test_db)
    manager.create_all_tables()
    assert test_db.exists()

    inspector = inspect(manager.engine)
    table_names = set(inspector.get_table_names())
    expected_tables = {
        "experiments",
        "tasks",
        "runs",
        "generated_projects",
        "screenshots",
        "automatic_metrics",
        "scores",
        "human_ratings",
    }
    assert expected_tables.issubset(table_names)

    with manager.get_session() as session:
        journal = session.execute(text("PRAGMA journal_mode;")).scalar()
        fk = session.execute(text("PRAGMA foreign_keys;")).scalar()
        timeout = session.execute(text("PRAGMA busy_timeout;")).scalar()

    assert str(journal).lower() == "wal"
    assert int(fk) == 1
    assert int(timeout) >= 5000


def test_sync_and_full_trace_run_001(isolated_workspace: Path) -> None:
    manager = DatabaseSessionManager(db_path=isolated_workspace / "trace.db")
    manager.create_all_tables()
    run_svc = RunService(manager, base_dir=isolated_workspace)

    sync_res = run_svc.sync_run_from_disk("run_001", base_outputs_dir=isolated_workspace / "outputs")
    assert sync_res["status"] == "SYNCED"

    trace = run_svc.get_run_detail("run_001")
    assert trace["run"]["id"] == "run_001"
    assert trace["run"]["ide_name"] == "cursor"
    assert trace["run"]["task_id"] == "T01"
    assert trace["project"]["file_count"] == 3
    assert trace["project"]["total_lines_of_code"] == 566
    assert {sc["viewport_width"] for sc in trace["screenshots"]} == {375, 768, 1440}
    assert len(trace["automatic_metrics"]) == 6
    assert trace["score"]["weighted_total_score"] == pytest.approx(91.94, abs=0.1)


def test_dynamic_recalculation_with_custom_weights(isolated_workspace: Path) -> None:
    manager = DatabaseSessionManager(db_path=isolated_workspace / "recalc.db")
    manager.create_all_tables()
    run_svc = RunService(manager, base_dir=isolated_workspace)
    run_svc.sync_run_from_disk("run_001", base_outputs_dir=isolated_workspace / "outputs")

    custom_scoring = isolated_workspace / "configs" / "scoring.yaml"
    custom_scoring.write_text(
        """weights:
  html_validity: 0.10
  accessibility: 0.20
  responsive: 0.20
  design_similarity: 0.30
  code_quality: 0.10
  runtime_cleanliness: 0.10
""",
        encoding="utf-8",
    )

    eval_svc = EvaluationService(
        manager,
        base_dir=isolated_workspace,
        config_dir=isolated_workspace / "configs",
    )
    updated_count = eval_svc.recalculate_scores()
    assert updated_count == 1

    expected_score = round(10.00 + 17.40 + 19.00 + 26.445 + 8.50 + 10.00, 2)
    trace_after = RunRepository(manager, base_dir=isolated_workspace).get_run_full_trace("run_001")
    assert trace_after["score"]["weighted_total_score"] == pytest.approx(expected_score, abs=0.05)

    report_disk = json.loads(
        (isolated_workspace / "outputs" / "run_001" / "metrics_report.json").read_text(encoding="utf-8")
    )
    assert report_disk["total_score"] == pytest.approx(expected_score, abs=0.05)
    assert report_disk["weights"]["design_similarity"] == 0.30


def test_task_repository_crud(isolated_workspace: Path) -> None:
    manager = DatabaseSessionManager(db_path=isolated_workspace / "tasks.db")
    manager.create_all_tables()
    PromptService(manager, base_dir=isolated_workspace).sync_all_tasks_from_disk()

    repo = TaskRepository(manager)
    all_tasks = repo.list_all()
    assert any(t["task_id"] == "T01" for t in all_tasks)

    repo.save_fields(
        task_id="T99",
        name="Test Task",
        title_vi="Bài tập kiểm thử",
        prompt_file="tasks/T99/prompt.txt",
        prompt_text="Prompt",
        reference_image="designs/T99_reference.png",
        expected_files=["index.html"],
        ui_requirements=["UI 1"],
        technical_requirements=["Tech 1"],
    )
    t99 = repo.get_by_id("T99")
    assert t99 is not None
    assert t99["title_vi"] == "Bài tập kiểm thử"
