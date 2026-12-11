"""Realtime log tailing & WebSocket job stream helpers."""

from pathlib import Path
from typing import Optional

from common.config.paths import REPO_ROOT
from modules.ws.schemas import RecentLogsResponse


class WsLogService:
    """Đọc log Loguru phục vụ API & WebSocket live tailing."""

    def __init__(self, base_dir: Optional[Path] = None):
        self.base_dir = Path(base_dir) if base_dir else REPO_ROOT

    def resolve_log_file(self) -> Optional[Path]:
        log_dir = self.base_dir / "logs"
        primary = log_dir / "webgenbench.log"
        if primary.exists():
            return primary
        if log_dir.exists():
            candidates = sorted(log_dir.glob("*.log"))
            if candidates:
                return candidates[0]
        return None

    def get_recent_logs(self, lines: int = 60) -> RecentLogsResponse:
        log_file = self.resolve_log_file()
        if not log_file:
            return RecentLogsResponse(file=None, lines=[])
        raw_lines = log_file.read_text(encoding="utf-8", errors="ignore").splitlines()
        return RecentLogsResponse(file=log_file.name, lines=raw_lines[-lines:])
