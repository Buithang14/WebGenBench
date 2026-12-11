"""Unit tests for Task/Prompt loading and PromptService."""

from pathlib import Path

import pytest

from common.database import DatabaseSessionManager
from common.exceptions import ResourceConflictError
from modules.prompt import (
    CreateTaskRequest,
    PromptService,
    list_available_tasks,
    load_task,
)


def test_load_task_t01_success(repo_root: Path) -> None:
    task = load_task("T01", base_dir=repo_root)
    assert task.meta.task_id == "T01"
    assert task.meta.name == "Login Form"
    assert "index.html" in task.meta.expected_files
    assert "style.css" in task.meta.expected_files
    assert "script.js" in task.meta.expected_files
    assert len(task.prompt_text) > 0
    assert task.reference_image_path.exists()
    assert task.image_dimensions == (1440, 900)


def test_load_nonexistent_task(repo_root: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_task("T99_INVALID", base_dir=repo_root)


def test_list_available_tasks(repo_root: Path) -> None:
    tasks = list_available_tasks(repo_root / "tasks")
    assert "T01" in tasks


def test_prompt_service_create_and_duplicate_conflict(isolated_workspace: Path) -> None:
    manager = DatabaseSessionManager(isolated_workspace / "prompt.db")
    manager.create_all_tables()
    service = PromptService(manager, base_dir=isolated_workspace)

    created = service.create_task(
        CreateTaskRequest(
            task_id="T09",
            name="Pricing Cards",
            title_vi="Bảng giá sản phẩm",
            prompt_text="Tạo bảng giá 3 cột",
        )
    )
    assert created.task_id == "T09"
    assert (isolated_workspace / "designs" / "T09_reference.png").exists()

    with pytest.raises(ResourceConflictError):
        service.create_task(
            CreateTaskRequest(task_id="T09", name="Dup", title_vi="Dup", prompt_text="x")
        )
