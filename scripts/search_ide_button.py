"""Tiện ích tìm chuỗi giao diện trong gói Electron của Cursor để xác định selector."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_SRC = ROOT_DIR / "backend" / "src"
if str(BACKEND_SRC) not in sys.path:
    sys.path.insert(0, str(BACKEND_SRC))

from common.config import load_settings  # noqa: E402
from common.logging import logger  # noqa: E402


def main() -> None:
    settings = load_settings()
    cursor_exe = Path(settings.executables.cursor)
    app_dir = cursor_exe.parent / "resources" / "app" / "out"
    if not app_dir.exists():
        logger.warning(f"Không tìm thấy thư mục Cursor out/: {app_dir}")
        return
    for p in app_dir.rglob("*.js"):
        try:
            content = p.read_text(encoding="utf-8", errors="ignore")
            if "classic editor" in content:
                logger.info(f"Match in {p.name}")
        except Exception:
            continue


if __name__ == "__main__":
    main()
