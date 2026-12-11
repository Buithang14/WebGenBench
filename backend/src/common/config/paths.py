"""Canonical filesystem paths for the WebGenBench Monorepo."""

import os
from pathlib import Path

# backend/src/common/config/paths.py -> parents[3] == backend/, parents[4] == WebGenBench/
_DEFAULT_BACKEND_DIR = Path(__file__).resolve().parents[3]
_DEFAULT_REPO_ROOT = _DEFAULT_BACKEND_DIR.parent


def get_repo_root() -> Path:
    env_root = os.environ.get("WEBGENBENCH_ROOT")
    return Path(env_root).resolve() if env_root else _DEFAULT_REPO_ROOT


REPO_ROOT = get_repo_root()
BACKEND_DIR = _DEFAULT_BACKEND_DIR
CONFIGS_DIR = REPO_ROOT / "configs"
TASKS_DIR = REPO_ROOT / "tasks"
DESIGNS_DIR = REPO_ROOT / "designs"
OUTPUTS_DIR = REPO_ROOT / "outputs"
STORAGE_DIR = REPO_ROOT / "storage"
DEFAULT_DB_PATH = STORAGE_DIR / "webgenbench.db"
LOGS_DIR = REPO_ROOT / "logs"
WORKSPACE_DIR = REPO_ROOT / "workspace"
FRONTEND_DIST_DIR = REPO_ROOT / "frontend" / "dist"
