"""Kiểm tra nhanh số bảng và số dòng dữ liệu trong SQLite storage/webgenbench.db."""

import sqlite3
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_SRC = ROOT_DIR / "backend" / "src"
if str(BACKEND_SRC) not in sys.path:
    sys.path.insert(0, str(BACKEND_SRC))

from common.config.paths import DEFAULT_DB_PATH  # noqa: E402
from common.logging import logger  # noqa: E402


def main() -> None:
    db_path = DEFAULT_DB_PATH
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
        tables = [row[0] for row in cur.fetchall()]
        logger.info(f"Danh sách bảng trong SQLite ({db_path}):")
        for table in tables:
            cur.execute(f"SELECT COUNT(*) FROM [{table}];")
            cnt = cur.fetchone()[0]
            logger.info(f" - Bảng '{table}': {cnt} dòng dữ liệu")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
