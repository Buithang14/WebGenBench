"""API integration tests for mutations: Tasks CRUD, Blind Rating security & Weights/System Config."""

import io
import json
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from app import create_app
from common.database import DatabaseSessionManager
from modules.prompt import PromptService
from modules.run import RunService


def _build_client(isolated_workspace: Path) -> TestClient:
    db = DatabaseSessionManager(db_path=isolated_workspace / "api_mut.db")
    db.create_all_tables()
    PromptService(db, base_dir=isolated_workspace).sync_task_from_disk("T01")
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


def test_tasks_create_update_and_upload_image(isolated_workspace: Path) -> None:
    with _build_client(isolated_workspace) as client:
        create_res = client.post(
            "/api/tasks",
            json={
                "task_id": "T09",
                "name": "Contact Form",
                "title_vi": "Biểu mẫu liên hệ",
                "prompt_text": "Tạo form liên hệ đẹp",
            },
        )
        assert create_res.status_code == 201
        assert create_res.json()["success"] is True
        assert create_res.json()["data"]["task_id"] == "T09"

        p_res = client.put("/api/tasks/T09/prompt", json={"prompt_text": "Prompt mới đã cập nhật"})
        assert p_res.status_code == 200
        assert p_res.json()["data"]["prompt_text"] == "Prompt mới đã cập nhật"

        req_res = client.put(
            "/api/tasks/T09/requirements",
            json={
                "ui_requirements": ["UI dòng 1", "UI dòng 2"],
                "technical_requirements": ["Tech dòng 1"],
            },
        )
        assert req_res.status_code == 200
        assert req_res.json()["data"]["ui_requirements"] == ["UI dòng 1", "UI dòng 2"]

        buf = io.BytesIO()
        Image.new("RGB", (800, 600), color="#0B57D0").save(buf, format="PNG")
        buf.seek(0)
        up_res = client.post(
            "/api/tasks/T09/reference-image",
            files={"file": ("ref.png", buf.getvalue(), "image/png")},
        )
        assert up_res.status_code == 200
        assert up_res.json()["data"]["image_dimensions"] == [800, 600]


def test_blind_rating_never_leaks_identity_and_saves_rating(isolated_workspace: Path) -> None:
    with _build_client(isolated_workspace) as client:
        samples_res = client.get("/api/rating/samples")
        assert samples_res.status_code == 200
        samples = samples_res.json()["data"]
        assert len(samples) == 1
        assert "run_id" not in samples[0]
        assert "ide_name" not in samples[0]
        bcode = samples[0]["blind_code"]

        detail_res = client.get(f"/api/rating/samples/{bcode}")
        assert detail_res.status_code == 200
        detail_text = json.dumps(detail_res.json()["data"])
        assert "run_id" not in detail_text
        assert "cursor" not in detail_text.lower()

        for rater_id, score_val in [("Rater_A", 5), ("Rater_B", 4)]:
            post_res = client.post(
                "/api/rating",
                json={
                    "blind_code": bcode,
                    "rater_id": rater_id,
                    "layout_score": score_val,
                    "aesthetics_score": score_val,
                    "readability_score": score_val,
                    "completeness_score": score_val,
                    "comment": f"Nhận xét từ {rater_id}",
                },
            )
            assert post_res.status_code == 201
            assert post_res.json()["success"] is True

        agr_res = client.get("/api/rating/agreement")
        assert agr_res.status_code == 200
        assert len(agr_res.json()["data"]["consensus"]) == 1
        assert agr_res.json()["data"]["consensus"][0]["rater_count"] == 2


def test_weights_and_system_config_endpoints(isolated_workspace: Path) -> None:
    with _build_client(isolated_workspace) as client:
        w_get = client.get("/api/config/weights")
        assert w_get.status_code == 200
        assert w_get.json()["data"]["weights"]["design_similarity"] == 0.25

        bad_res = client.put(
            "/api/config/weights",
            json={
                "html_validity": 0.5,
                "accessibility": 0.5,
                "responsive": 0.5,
                "design_similarity": 0.0,
                "code_quality": 0.0,
                "runtime_cleanliness": 0.0,
            },
        )
        assert bad_res.status_code == 400
        assert bad_res.json()["success"] is False
        assert bad_res.json()["error"]["code"] == "VALIDATION_ERROR"

        ok_res = client.put(
            "/api/config/weights",
            json={
                "html_validity": 0.10,
                "accessibility": 0.20,
                "responsive": 0.20,
                "design_similarity": 0.30,
                "code_quality": 0.10,
                "runtime_cleanliness": 0.10,
            },
        )
        assert ok_res.status_code == 200
        assert ok_res.json()["data"]["recalculated_runs"] == 1

        sys_get = client.get("/api/config/system")
        assert sys_get.status_code == 200
        sys_data = sys_get.json()["data"]
        sys_put = client.put(
            "/api/config/system",
            json={
                "executables": sys_data["settings"]["executables"],
                "timing": {
                    "timeout_seconds": 240,
                    "quiet_period_seconds": 12,
                    "cooldown_seconds": 8,
                },
                "tools": {
                    k: {"fixed_model": v["fixed_model"], "agent_name": v["agent_name"]}
                    for k, v in sys_data["tools"].items()
                },
            },
        )
        assert sys_put.status_code == 200
        assert sys_put.json()["data"]["settings"]["timing"]["timeout_seconds"] == 240
