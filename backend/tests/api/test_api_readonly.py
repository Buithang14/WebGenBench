"""API integration tests for read-only endpoints, Run Inspector & exports (ApiResponse envelope)."""

from pathlib import Path

from fastapi.testclient import TestClient

from app import create_app
from common.database import DatabaseSessionManager
from modules.run import RunService


def _build_client(isolated_workspace: Path) -> TestClient:
    db = DatabaseSessionManager(db_path=isolated_workspace / "api_ro.db")
    db.create_all_tables()
    RunService(db, base_dir=isolated_workspace).sync_run_from_disk(
        "run_001", base_outputs_dir=isolated_workspace / "outputs"
    )
    app = create_app(
        base_dir=isolated_workspace,
        db_manager=db,
        config_dir=isolated_workspace / "configs",
        sync_on_startup=False,
    )
    return TestClient(app)


def test_overview_tasks_and_runs_endpoints(isolated_workspace: Path) -> None:
    with _build_client(isolated_workspace) as client:
        health = client.get("/api/health").json()
        assert health["success"] is True
        assert health["data"]["status"] == "ok"

        ov = client.get("/api/overview")
        assert ov.status_code == 200
        ov_body = ov.json()
        assert ov_body["success"] is True
        ov_data = ov_body["data"]
        assert ov_data["kpis"]["total_runs"] == 1
        assert ov_data["kpis"]["successful_runs"] == 1
        assert len(ov_data["radar_series"]) == 1
        assert "cursor" in ov_data["tools"]

        tasks_res = client.get("/api/tasks")
        assert tasks_res.status_code == 200
        tasks_list = tasks_res.json()["data"]
        assert len(tasks_list) == 1
        assert tasks_list[0]["task_id"] == "T01"
        assert tasks_list[0]["reference_image_url"] == "/assets/designs/T01_reference.png"

        t01 = client.get("/api/tasks/T01")
        assert t01.status_code == 200
        assert t01.json()["data"]["name"] == "Login Form"

        img_res = client.get("/assets/designs/T01_reference.png")
        assert img_res.status_code == 200
        assert img_res.headers["content-type"].startswith("image/")

        runs_res = client.get("/api/runs?ide=cursor")
        assert runs_res.status_code == 200
        assert len(runs_res.json()["data"]) == 1

        detail_res = client.get("/api/runs/run_001")
        assert detail_res.status_code == 200
        detail = detail_res.json()["data"]
        assert detail["run"]["id"] == "run_001"
        assert len(detail["screenshots"]) == 3
        assert detail["has_render_report"] is True

        files_res = client.get("/api/runs/run_001/files")
        assert files_res.status_code == 200
        file_names = [f["name"] for f in files_res.json()["data"]]
        assert "index.html" in file_names

        code_res = client.get("/api/runs/run_001/files/index.html")
        assert code_res.status_code == 200
        assert "<html" in code_res.json()["data"]["content"].lower()

        traversal_res = client.get("/api/runs/run_001/files/../../run_metadata.json")
        assert traversal_res.status_code in (400, 404)


def test_analytics_and_export_endpoints(isolated_workspace: Path) -> None:
    with _build_client(isolated_workspace) as client:
        rep = client.get("/api/analytics/report")
        assert rep.status_code == 200
        rep_json = rep.json()["data"]
        assert rep_json["success_run_count"] == 1
        assert len(rep_json["table1_ide_comparison"]) > 0
        assert len(rep_json["master_dataset"]) == 1

        csv_res = client.get("/api/export/csv/master")
        assert csv_res.status_code == 200
        assert csv_res.content.startswith(b"\xef\xbb\xbf")

        json_res = client.get("/api/export/json")
        assert json_res.status_code == 200
        assert isinstance(json_res.json(), list)
        assert json_res.json()[0]["run"]["id"] == "run_001"

        md_res = client.get("/api/export/markdown")
        assert md_res.status_code == 200
        assert "# BÁO CÁO KẾT QUẢ THỰC NGHIỆM WEBGENBENCH" in md_res.text
