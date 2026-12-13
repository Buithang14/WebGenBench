"""Tiện ích Windows kiểm tra cây control UIA của Cursor/Windsurf/VS Code đang mở."""

import sys
from pathlib import Path

import pywinauto

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_SRC = ROOT_DIR / "backend" / "src"
if str(BACKEND_SRC) not in sys.path:
    sys.path.insert(0, str(BACKEND_SRC))

from common.logging import logger  # noqa: E402
from engines.ide_automation import ensure_interactive_desktop  # noqa: E402


def main() -> None:
    ensure_interactive_desktop()
    desktop = pywinauto.Desktop(backend="uia")
    for win in desktop.windows():
        try:
            title = win.window_text()
            if "Cursor" in title or "Windsurf" in title or "Visual Studio Code" in title:
                logger.info(f"Found window: {title} | Handle={win.handle}")
                for elem in win.descendants():
                    ctrl = elem.element_info.control_type
                    name = elem.element_info.name
                    auto_id = elem.element_info.automation_id
                    if ctrl in ("Button", "MenuItem", "Hyperlink", "TabItem"):
                        logger.debug(f"   [{ctrl}] name='{name}' auto_id='{auto_id}'")
        except Exception:
            continue


if __name__ == "__main__":
    main()
