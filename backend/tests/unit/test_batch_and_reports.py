"""Unit tests for Matrix Generation, BatchRunner, BatchExperimentRunner, IRR & Report Tables."""

from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from click.testing import CliRunner

import cli.commands as cli_mod
from common.database import DatabaseSessionManager
from engines.evaluator import (
    calculate_descriptive_stats,
    calculate_sample_consensus,
    classify_agreement_landis_koch,
    compute_agreement_from_records,
    compute_icc_2_1,
    compute_krippendorff_alpha,
    compute_weighted_cohens_kappa,
    format_mean_sd,
)
from modules.benchmark import (
    BatchExperimentRunner,
    BatchRunner,
    Experiment,
    generate_experiment_matrix,
)
from modules.evaluation import HumanRating, Score
from modules.prompt import Task
from modules.report import ReportService
from modules.run import GeneratedProject, Run


def _seed_sample_db(tmp_path: Path) -> DatabaseSessionManager:
    db = DatabaseSessionManager(db_path=tmp_path / "m15_test.db")
    db.create_all_tables()

    with db.get_session() as session:
        exp = Experiment(name="exp_m15_demo", description="Demo M15", status="IN_PROGRESS")
        session.add(exp)
        session.flush()

        for idx in range(1, 9):
            tid = f"T0{idx}"
            if session.get(Task, tid) is None:
                session.add(Task(task_id=tid, name=f"Task {tid}", prompt_text=f"Prompt {tid}"))
        session.flush()

        sample_runs = [
            ("r_cur_t1_txt", "cursor", "T01", "text_only", "SUCCESS", 80.0, 70.0, 40.0, 200, "Sample #001"),
            ("r_cur_t1_img", "cursor", "T01", "text_image", "SUCCESS", 90.0, 88.0, 50.0, 240, "Sample #002"),
            ("r_win_t1_txt", "windsurf", "T01", "text_only", "SUCCESS", 75.0, 65.0, 30.0, 180, "Sample #003"),
            ("r_win_t1_img", "windsurf", "T01", "text_image", "SUCCESS", 85.0, 80.0, 35.0, 210, "Sample #004"),
            ("r_vsc_t2_txt", "vscode", "T02", "text_only", "SUCCESS", 88.0, 82.0, 60.0, 300, "Sample #005"),
            ("r_vsc_t2_img", "vscode", "T02", "text_image", "SUCCESS", 94.0, 92.0, 70.0, 320, "Sample #006"),
            ("r_cur_pending", "cursor", "T03", "text_only", "PENDING", 0.0, 0.0, 0.0, 0, "Sample #007"),
            ("r_win_failed", "windsurf", "T03", "text_image", "FAILED", 0.0, 0.0, 12.0, 0, "Sample #008"),
        ]

        for rid, ide, tid, cond, status, tot, des, dur, loc, blind in sample_runs:
            session.add(
                Run(
                    id=rid,
                    experiment_id=exp.id,
                    ide_name=ide,
                    agent_name=f"{ide}_agent",
                    model_name="fixed_model",
                    task_id=tid,
                    prompt_condition=cond,
                    repetition_num=1,
                    prompt_used="demo prompt",
                    duration_seconds=dur,
                    status=status,
                    blind_code=blind,
                )
            )
            session.flush()
            if status == "SUCCESS":
                session.add(
                    GeneratedProject(
                        run_id=rid,
                        folder_path=f"outputs/{rid}/project",
                        entry_html_file="index.html",
                        file_count=3,
                        total_lines_of_code=loc,
                        sha256_hash="a" * 64,
                        files_json='["index.html","style.css","script.js"]',
                    )
                )
                session.add(
                    Score(
                        run_id=rid,
                        html_validity_score=95.0,
                        accessibility_score=90.0,
                        responsive_score=100.0,
                        design_similarity_score=des,
                        code_quality_score=92.0,
                        runtime_cleanliness_score=100.0,
                        weighted_total_score=tot,
                        weights_snapshot_json="{}",
                    )
                )

        human_data = [
            ("r_cur_t1_txt", "Sample #001", "rater_A", 4, 4, 5, 4, 4.25),
            ("r_cur_t1_txt", "Sample #001", "rater_B", 4, 4, 5, 4, 4.25),
            ("r_cur_t1_img", "Sample #002", "rater_A", 5, 5, 5, 5, 5.0),
            ("r_cur_t1_img", "Sample #002", "rater_B", 5, 4, 5, 5, 4.75),
            ("r_win_t1_txt", "Sample #003", "rater_A", 3, 3, 4, 3, 3.25),
            ("r_win_t1_txt", "Sample #003", "rater_B", 3, 3, 4, 4, 3.5),
            ("r_vsc_t2_img", "Sample #006", "rater_A", 5, 5, 4, 5, 4.75),
            ("r_vsc_t2_img", "Sample #006", "rater_B", 5, 5, 4, 5, 4.75),
        ]
        for rid, bcode, rater, l_s, a_s, rd_s, c_s, avg_s in human_data:
            session.add(
                HumanRating(
                    run_id=rid,
                    blind_code=bcode,
                    rater_id=rater,
                    layout_score=l_s,
                    aesthetics_score=a_s,
                    readability_score=rd_s,
                    completeness_score=c_s,
                    average_rating=avg_s,
                )
            )
    return db


def test_matrix_144_and_batch_runner(tmp_path: Path, repo_root: Path) -> None:
    db_mgr = DatabaseSessionManager(db_path=tmp_path / "matrix.db")
    db_mgr.create_all_tables()

    runner_compat = BatchRunner(repetitions=2, db_manager=db_mgr)
    mat = runner_compat.generate_full_matrix(ides=["cursor"], tasks=["T01"], repetitions=2)
    assert len(mat) == 4
    assert runner_compat.get_matrix_progress(mat)["pending_count"] == 4

    res1 = generate_experiment_matrix(
        experiment_id="exp_test_144",
        repetitions=3,
        seed=42,
        overwrite=False,
        db_manager=db_mgr,
        base_dir=repo_root,
    )
    assert res1["total_planned"] == 144
    assert res1["created_count"] == 144
    assert res1["breakdown_by_ide"] == {"cursor": 48, "windsurf": 48, "vscode": 48}

    res2 = generate_experiment_matrix(
        experiment_id="exp_test_144",
        repetitions=3,
        seed=42,
        overwrite=False,
        db_manager=db_mgr,
        base_dir=repo_root,
    )
    assert res2["created_count"] == 0
    assert res2["skipped_existing_count"] == 144


def test_batch_experiment_runner_grouping_and_retry(tmp_path: Path, repo_root: Path) -> None:
    db_mgr = DatabaseSessionManager(db_path=tmp_path / "batch_exec.db")
    generate_experiment_matrix(
        experiment_id="exp_small_6",
        repetitions=1,
        seed=99,
        db_manager=db_mgr,
        ides=["cursor", "windsurf", "vscode"],
        tasks=["T01"],
        conditions=["text_only", "text_image"],
        base_dir=repo_root,
    )

    executed_order: List[str] = []

    def fake_executor(
        ide_name: str,
        task_id: str,
        condition: str,
        run_id: str,
        timeout_seconds: int = 180,
        quiet_period_seconds: int = 10,
    ) -> Dict[str, Any]:
        executed_order.append(f"{ide_name}:{condition}")
        if ide_name == "windsurf" and condition == "text_only":
            return {"run_id": run_id, "status": "TIMEOUT", "duration_seconds": 180.0, "error_message": "Timeout"}
        if ide_name == "windsurf" and condition == "text_image":
            raise RuntimeError("Crash")
        return {"run_id": run_id, "status": "SUCCESS", "duration_seconds": 12.5}

    def fake_evaluator(run_id: str, task_id: str | None = None) -> Dict[str, Any]:
        return {"run_id": run_id, "task_id": task_id, "total_score": 92.5}

    runner = BatchExperimentRunner(
        experiment_id="exp_small_6",
        db_manager=db_mgr,
        run_executor=fake_executor,
        evaluator_fn=fake_evaluator,
    )
    res = runner.run_batch(cooldown_seconds=0)
    assert res["succeeded"] == 4
    assert res["timeout"] == 1
    assert res["failed"] == 1
    assert executed_order == [
        "cursor:text_only",
        "cursor:text_image",
        "windsurf:text_only",
        "windsurf:text_image",
        "vscode:text_only",
        "vscode:text_image",
    ]


def test_irr_agreement_and_four_report_tables(tmp_path: Path) -> None:
    stats = calculate_descriptive_stats([4.0, 5.0, 3.0, 4.0])
    assert stats["mean"] == 4.0
    consensus = calculate_sample_consensus(
        [
            {"layout_score": 4, "aesthetics_score": 5, "readability_score": 4, "completeness_score": 5, "average_rating": 4.5},
            {"layout_score": 4, "aesthetics_score": 4, "readability_score": 4, "completeness_score": 4, "average_rating": 4.0},
        ]
    )
    assert consensus["overall_avg"] == 4.25

    perfect_mat = np.array([[1, 1], [2, 2], [3, 3], [4, 4], [5, 5]], dtype=float)
    assert compute_icc_2_1(perfect_mat) == 1.0
    assert compute_weighted_cohens_kappa([1, 2, 3, 4, 5], [1, 2, 3, 4, 5]) == 1.0
    assert compute_krippendorff_alpha(perfect_mat) == 1.0
    assert classify_agreement_landis_koch(0.85) == "Rất tốt"
    assert format_mean_sd([80.0, 90.0]) == "85.00 ± 7.07"
    assert compute_agreement_from_records([])["status"] == "NO_DATA"

    db = _seed_sample_db(tmp_path)
    report_svc = ReportService(db)
    bundle = report_svc.generate_all_report_tables(experiment_id="exp_m15_demo")
    assert bundle["success_run_count"] == 6
    assert bundle["agreement_summary"]["status"] == "SUCCESS"
    assert bundle["agreement_summary"]["overall_icc"] > 0.80

    out_dir = tmp_path / "reports"
    exp_res = report_svc.export_reports_to_directory(out_dir, experiment_id="exp_m15_demo")
    assert len(exp_res["exported_files"]) == 6
    for path_str in exp_res["exported_files"].values():
        p = Path(path_str)
        assert p.read_bytes().startswith(b"\xef\xbb\xbf")
        assert len(pd.read_csv(p, encoding="utf-8-sig")) >= 0


def test_cli_check_config_and_export_report(tmp_path: Path, monkeypatch) -> None:
    db = _seed_sample_db(tmp_path)
    monkeypatch.setattr(cli_mod, "_create_db_manager", lambda: db)
    out_dir = tmp_path / "cli_reports"

    runner = CliRunner()
    chk = runner.invoke(cli_mod.cli, ["check-config"])
    assert chk.exit_code == 0, chk.output

    exp = runner.invoke(
        cli_mod.cli,
        ["export-report", "--output-dir", str(out_dir), "--experiment-id", "exp_m15_demo"],
    )
    assert exp.exit_code == 0, exp.output
    assert (out_dir / "master_dataset.csv").exists()
