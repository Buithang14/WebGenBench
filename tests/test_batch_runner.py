"""tests/test_batch_runner.py
Kiểm thử cho Milestone 14:
- assign_blind_codes (xáo trộn tái lập Sample #001 -> Sample #144)
- generate_experiment_matrix (sinh 144 tổ hợp duy nhất, idempotent, không ghi đè run_001)
- BatchExperimentRunner (gom nhóm theo IDE, resume bỏ qua SUCCESS, bắt lỗi TIMEOUT/FAILED không sập lô, retry_failed)
"""

from pathlib import Path
from typing import Dict, Any, List

from experiment.matrix_generator import generate_experiment_matrix
from experiment.batch_runner import BatchExperimentRunner
from qualitative.blind_mapper import assign_blind_codes
from storage.db_manager import DBManager
from storage.models import Experiment, Run


def test_assign_blind_codes_unique_shuffled_and_reproducible():
    records_a = [{"run_id": f"r_{i:03d}"} for i in range(1, 145)]
    records_b = [{"run_id": f"r_{i:03d}"} for i in range(1, 145)]

    assign_blind_codes(records_a, seed=42)
    assign_blind_codes(records_b, seed=42)

    codes_a = [r["blind_code"] for r in records_a]
    codes_b = [r["blind_code"] for r in records_b]

    expected_set = {f"Sample #{i:03d}" for i in range(1, 145)}
    assert len(codes_a) == 144
    assert set(codes_a) == expected_set
    # Tái lập tuyệt đối khi cùng seed
    assert codes_a == codes_b
    # Đảm bảo đã xáo trộn, không phải thứ tự tuyến tính 001..144
    assert codes_a != [f"Sample #{i:03d}" for i in range(1, 145)]


def test_generate_experiment_matrix_144_and_idempotent(tmp_path: Path):
    db_mgr = DBManager(db_path=tmp_path / "matrix_test.db")
    db_mgr.init_db(auto_sync_tasks=True)

    # Tạo sẵn 1 lượt chạy độc lập run_001 để kiểm tra không bị mất hay ghi đè
    with db_mgr.get_session() as session:
        session.add(
            Run(
                id="run_001",
                ide_name="cursor",
                task_id="T01",
                prompt_condition="text_only",
                prompt_used="Standalone test run",
                status="SUCCESS",
                blind_code="Sample_run_001",
            )
        )

    # Lần gọi 1: Sinh đủ 144 lượt
    res1 = generate_experiment_matrix(
        experiment_id="exp_test_144",
        repetitions=3,
        seed=42,
        overwrite=False,
        db_manager=db_mgr,
    )
    assert res1["total_planned"] == 144
    assert res1["created_count"] == 144
    assert res1["skipped_existing_count"] == 0
    assert res1["breakdown_by_ide"] == {"cursor": 48, "windsurf": 48, "vscode": 48}
    assert res1["breakdown_by_condition"] == {"text_only": 72, "text_image": 72}

    # Lần gọi 2 (idempotent, overwrite=False): Không tạo trùng lặp
    res2 = generate_experiment_matrix(
        experiment_id="exp_test_144",
        repetitions=3,
        seed=42,
        overwrite=False,
        db_manager=db_mgr,
    )
    assert res2["created_count"] == 0
    assert res2["skipped_existing_count"] == 144

    # Kiểm tra trong SQLite
    with db_mgr.get_session() as session:
        exp = session.query(Experiment).filter(Experiment.name == "exp_test_144").first()
        assert exp is not None
        exp_runs = session.query(Run).filter(Run.experiment_id == exp.id).all()
        assert len(exp_runs) == 144
        assert all(r.status == "PENDING" for r in exp_runs)

        blind_codes = {r.blind_code for r in exp_runs}
        assert blind_codes == {f"Sample #{i:03d}" for i in range(1, 145)}

        # Kiểm tra run_001 độc lập vẫn còn nguyên
        standalone = session.query(Run).filter(Run.id == "run_001").first()
        assert standalone is not None
        assert standalone.status == "SUCCESS"
        assert standalone.experiment_id is None


def test_batch_experiment_runner_ide_grouping_resume_and_error_recovery(tmp_path: Path):
    db_mgr = DBManager(db_path=tmp_path / "batch_exec.db")
    db_mgr.init_db(auto_sync_tasks=True)

    # Sinh ma trận thu gọn: 3 IDE x 1 Task x 2 Conditions x 1 Rep = 6 lượt
    generate_experiment_matrix(
        experiment_id="exp_small_6",
        repetitions=1,
        seed=99,
        db_manager=db_mgr,
        ides=["cursor", "windsurf", "vscode"],
        tasks=["T01"],
        conditions=["text_only", "text_image"],
    )

    executed_order: List[str] = []
    evaluated_ids: List[str] = []

    def fake_executor(
        ide_name: str,
        task_id: str,
        condition: str,
        run_id: str,
        timeout_seconds: int = 180,
        quiet_period_seconds: int = 10,
    ) -> Dict[str, Any]:
        executed_order.append(f"{ide_name}:{condition}")
        # Giả lập 1 lượt TIMEOUT và 1 lượt ném ngoại lệ bất ngờ
        if ide_name == "windsurf" and condition == "text_only":
            return {
                "run_id": run_id,
                "status": "TIMEOUT",
                "duration_seconds": 180.0,
                "error_message": "Simulated timeout",
            }
        if ide_name == "windsurf" and condition == "text_image":
            raise RuntimeError("Simulated IDE crash")
        return {
            "run_id": run_id,
            "status": "SUCCESS",
            "duration_seconds": 12.5,
            "error_message": None,
        }

    def fake_evaluator(run_id: str, task_id: str = None) -> Dict[str, Any]:
        evaluated_ids.append(run_id)
        return {"run_id": run_id, "task_id": task_id, "total_score": 92.5}

    runner = BatchExperimentRunner(
        experiment_id="exp_small_6",
        db_manager=db_mgr,
        run_executor=fake_executor,
        evaluator_fn=fake_evaluator,
    )

    # 1. Chạy toàn bộ 6 lượt (cooldown=0 để test nhanh)
    res = runner.run_batch(cooldown_seconds=0)
    assert res["planned_in_batch"] == 6
    assert res["processed"] == 6
    assert res["succeeded"] == 4
    assert res["timeout"] == 1
    assert res["failed"] == 1
    assert res["interrupted"] is False

    # Kiểm tra thứ tự gom nhóm đúng từng IDE: cursor (2) -> windsurf (2) -> vscode (2)
    assert executed_order == [
        "cursor:text_only",
        "cursor:text_image",
        "windsurf:text_only",
        "windsurf:text_image",
        "vscode:text_only",
        "vscode:text_image",
    ]
    assert len(evaluated_ids) == 4

    summary = runner.get_status_summary()
    assert summary["counts"]["SUCCESS"] == 4
    assert summary["counts"]["TIMEOUT"] == 1
    assert summary["counts"]["FAILED"] == 1
    assert summary["counts"]["PENDING"] == 0
    assert summary["by_ide"]["cursor"]["completion_percent"] == 100.0
    assert summary["by_ide"]["windsurf"]["completion_percent"] == 0.0
    assert summary["by_ide"]["vscode"]["completion_percent"] == 100.0

    # 2. Resume bình thường (retry_failed=False): Không còn lượt PENDING -> bỏ qua toàn bộ SUCCESS
    executed_order.clear()
    res_resume = runner.run_batch(retry_failed=False, cooldown_seconds=0)
    assert res_resume["planned_in_batch"] == 0
    assert executed_order == []

    # 3. Retry failed (retry_failed=True): Chỉ chạy lại đúng 2 lượt lỗi của windsurf, bỏ qua 4 lượt SUCCESS
    def fixed_executor(**kwargs) -> Dict[str, Any]:
        executed_order.append(f"{kwargs['ide_name']}:{kwargs['condition']}")
        return {"run_id": kwargs["run_id"], "status": "SUCCESS", "duration_seconds": 10.0, "error_message": None}

    retry_runner = BatchExperimentRunner(
        experiment_id="exp_small_6",
        db_manager=db_mgr,
        run_executor=fixed_executor,
        evaluator_fn=fake_evaluator,
    )
    res_retry = retry_runner.run_batch(retry_failed=True, cooldown_seconds=0)
    assert res_retry["planned_in_batch"] == 2
    assert res_retry["succeeded"] == 2
    assert executed_order == ["windsurf:text_only", "windsurf:text_image"]

    final_summary = retry_runner.get_status_summary()
    assert final_summary["counts"]["SUCCESS"] == 6
    assert final_summary["completion_percent"] == 100.0
    assert final_summary["experiment_status"] == "COMPLETED"

