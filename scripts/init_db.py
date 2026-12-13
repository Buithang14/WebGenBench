"""Khởi tạo và đồng bộ CSDL SQLite (8 bảng, WAL mode) cho WebGenBench."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_SRC = ROOT_DIR / "backend" / "src"
if str(BACKEND_SRC) not in sys.path:
    sys.path.insert(0, str(BACKEND_SRC))

from common.database import DatabaseSessionManager  # noqa: E402
from common.logging import logger  # noqa: E402
from modules.prompt import PromptService  # noqa: E402
from modules.run import RunService  # noqa: E402


def main() -> None:
    db_manager = DatabaseSessionManager()
    db_manager.create_all_tables()
    prompt_svc = PromptService(db_manager=db_manager, base_dir=ROOT_DIR)
    prompt_svc.sync_all_tasks_from_disk()
    run_svc = RunService(db_manager=db_manager, base_dir=ROOT_DIR)
    synced = run_svc.sync_missing_outputs(ROOT_DIR / "outputs")
    logger.success(
        f"CSDL sẵn sàng tại {db_manager.db_path} "
        f"(Tasks={len(prompt_svc.list_tasks())}, Run đồng bộ mới={synced})."
    )


if __name__ == "__main__":
    main()
