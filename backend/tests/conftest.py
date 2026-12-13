"""Shared pytest configuration and fixtures ensuring backend/src is importable."""

import shutil
import sys
from pathlib import Path

import pytest

BACKEND_SRC = Path(__file__).resolve().parents[1] / "src"
REPO_ROOT = BACKEND_SRC.parent.parent
if str(BACKEND_SRC) not in sys.path:
    sys.path.insert(0, str(BACKEND_SRC))

from common.database import DatabaseSessionManager  # noqa: E402
from modules.prompt import PromptService  # noqa: E402


@pytest.fixture()
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture()
def isolated_workspace(tmp_path: Path) -> Path:
    """Create an isolated repo-like temp workspace with T01, configs, and outputs/run_001."""
    for folder in ("tasks", "designs", "outputs", "configs", "logs"):
        (tmp_path / folder).mkdir(parents=True, exist_ok=True)

    shutil.copytree(REPO_ROOT / "tasks" / "T01_login", tmp_path / "tasks" / "T01_login")
    shutil.copy2(REPO_ROOT / "designs" / "T01_reference.png", tmp_path / "designs" / "T01_reference.png")
    shutil.copytree(REPO_ROOT / "outputs" / "run_001", tmp_path / "outputs" / "run_001")
    for cfg in ("scoring.yaml", "settings.yaml", "tools.yaml"):
        shutil.copy2(REPO_ROOT / "configs" / cfg, tmp_path / "configs" / cfg)
    (tmp_path / "logs" / "webgenbench.log").write_text("2026-12-11 | INFO | Boot ok\n", encoding="utf-8")
    return tmp_path


@pytest.fixture()
def db_manager(tmp_path: Path) -> DatabaseSessionManager:
    manager = DatabaseSessionManager(db_path=tmp_path / "test_webgenbench.db")
    manager.create_all_tables()
    return manager


@pytest.fixture()
def seeded_db(isolated_workspace: Path) -> DatabaseSessionManager:
    manager = DatabaseSessionManager(db_path=isolated_workspace / "test_seeded.db")
    manager.create_all_tables()
    PromptService(manager, base_dir=isolated_workspace).sync_task_from_disk("T01")
    return manager
