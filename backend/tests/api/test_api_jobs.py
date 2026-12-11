"""API integration tests for Matrix Generation, JobManager AutomationLock (409) & WebSocket progress."""

import threading
from pathlib import Path
from typing import Any, Dict

from fastapi.testclient import TestClient

from app import create_app
from common.database import DatabaseSessionManager
from modules.benchmark import JobManager
from modules.prompt import PromptService


def _build_jobs_client(isolated_workspace: Path, run_executor=None, evaluator_fn=None) -> TestClient:
    db = DatabaseSessionManager(db_path=isolated_workspace / "api_jobs.db")
    db.create_all_tables()
    PromptService(db, base_dir=isolated_workspace).sync_task_from_disk("T01")

    jm = JobManager(
        db_manager=db,
        base_dir=isolated_workspace,
        config_dir=isolated_workspace / "configs",
        run_executor=run_executor,
        evaluator_fn=evaluator_fn,
    )

    app = create_app(
        base_dir=isolated_workspace,
        db_manager=db,
        config_dir=isolated_workspace / "configs",
        job_manager=jm,
        sync_on_startup=False,
    )
    return TestClient(app)


def test_matrix_and_batch_job_with_lock_and_websocket(isolated_workspace: Path) -> None:
    gate = threading.Event()

    def slow_executor(
        ide_name: str,
        task_id: str,
        condition: str,
        run_id: str,
        timeout_seconds: int = 180,
        quiet_period_seconds: int = 10,
    ) -> Dict[str, Any]:
        gate.wait(timeout=3.0)
        return {
            "run_id": run_id,
            "status": "SUCCESS",
            "duration_seconds": 1.2,
            "error_message": None,
        }

    def fake_evaluator(run_id: str, task_id: str | None = None) -> Dict[str, Any]:
        return {"run_id": run_id, "task_id": task_id, "total_score": 88.5}

    with _build_jobs_client(isolated_workspace, run_executor=slow_executor, evaluator_fn=fake_evaluator) as client:
        gen_res = client.post(
            "/api/experiments/matrix",
            json={"experiment_id": "exp_api_demo", "repetitions": 1, "seed": 42},
        )
        assert gen_res.status_code == 200
        assert gen_res.json()["success"] is True

        st_res = client.get("/api/experiments/exp_api_demo/status")
        assert st_res.status_code == 200
        assert st_res.json()["data"]["total"] >= 2

        b_res = client.post(
            "/api/jobs/batch-run",
            json={"experiment_id": "exp_api_demo", "limit": 2, "cooldown_seconds": 0},
        )
        assert b_res.status_code == 202
        job_id = b_res.json()["data"]["job_id"]

        conflict_res = client.post(
            "/api/jobs/single-run",
            json={"ide_name": "cursor", "task_id": "T01", "condition": "text_only"},
        )
        assert conflict_res.status_code == 409
        assert conflict_res.json()["success"] is False
        assert conflict_res.json()["error"]["code"] == "AUTOMATION_BUSY"

        gate.set()
        with client.websocket_connect(f"/ws/jobs/{job_id}") as ws:
            final_msg = None
            for _ in range(15):
                msg = ws.receive_json()
                final_msg = msg
                if msg["status"] in ("COMPLETED", "FAILED", "CANCELLED"):
                    break
            assert final_msg is not None
            assert final_msg["status"] == "COMPLETED"
            assert final_msg["result"]["succeeded"] == 2

        logs_res = client.get("/api/logs/recent?lines=10")
        assert logs_res.status_code == 200
        assert len(logs_res.json()["data"]["lines"]) >= 1
