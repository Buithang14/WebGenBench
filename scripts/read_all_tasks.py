"""Liệt kê toàn bộ bài tập benchmark trong thư mục tasks/."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_SRC = ROOT_DIR / "backend" / "src"
if str(BACKEND_SRC) not in sys.path:
    sys.path.insert(0, str(BACKEND_SRC))

from common.logging import logger  # noqa: E402
from modules.prompt import list_available_tasks, load_task  # noqa: E402


def main() -> None:
    task_ids = list_available_tasks(ROOT_DIR / "tasks")
    logger.info(f"Tìm thấy {len(task_ids)} bài tập trong tasks/: {', '.join(task_ids)}")
    for tid in task_ids:
        data = load_task(tid, base_dir=ROOT_DIR)
        logger.info(f"[{data.meta.task_id}] {data.meta.name} | {data.meta.title_vi}")


if __name__ == "__main__":
    main()
