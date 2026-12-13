"""Thin FastAPI router for Recent Logs & WebSocket realtime feeds (/ws/jobs/{job_id}, /ws/logs)."""

import asyncio
from pathlib import Path

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect

from common.config.paths import REPO_ROOT
from common.dependencies import get_base_dir
from common.schemas import ApiResponse, sanitize_for_json
from modules.benchmark.service import JobManager
from modules.ws.schemas import RecentLogsResponse
from modules.ws.service import WsLogService

router = APIRouter(tags=["realtime"])


def _get_log_service(base_dir: Path = Depends(get_base_dir)) -> WsLogService:
    return WsLogService(base_dir=base_dir)


@router.get("/api/logs/recent", response_model=ApiResponse[RecentLogsResponse])
def get_recent_logs(
    lines: int = Query(default=60, ge=1, le=500),
    service: WsLogService = Depends(_get_log_service),
) -> ApiResponse[RecentLogsResponse]:
    return ApiResponse(data=service.get_recent_logs(lines=lines))


@router.websocket("/ws/jobs/{job_id}")
async def ws_job_progress(websocket: WebSocket, job_id: str) -> None:
    await websocket.accept()
    jm: JobManager = getattr(websocket.app.state, "job_manager", None) or JobManager()
    loop = asyncio.get_running_loop()
    q = jm.subscribe(job_id, loop)
    try:
        initial = jm.get_job(job_id)
        if not initial:
            await websocket.send_json({"error": f"Không tìm thấy job '{job_id}'."})
            await websocket.close(code=1008)
            return
        await websocket.send_json(sanitize_for_json(initial))
        if initial["status"] in ("COMPLETED", "FAILED", "CANCELLED"):
            await websocket.close(code=1000)
            return

        while True:
            snapshot = await q.get()
            await websocket.send_json(sanitize_for_json(snapshot))
            if snapshot.get("status") in ("COMPLETED", "FAILED", "CANCELLED"):
                break
    except WebSocketDisconnect:
        pass
    finally:
        jm.unsubscribe(job_id, loop, q)


@router.websocket("/ws/logs")
async def ws_live_logs(websocket: WebSocket) -> None:
    await websocket.accept()
    base_dir: Path = getattr(websocket.app.state, "base_dir", REPO_ROOT)
    log_service = WsLogService(base_dir=base_dir)
    try:
        log_file = log_service.resolve_log_file()
        last_offset = 0
        if log_file and log_file.exists():
            content = log_file.read_text(encoding="utf-8", errors="ignore")
            lines = content.splitlines()
            await websocket.send_json({"type": "snapshot", "lines": lines[-60:]})
            last_offset = log_file.stat().st_size
        else:
            await websocket.send_json({"type": "snapshot", "lines": []})

        while True:
            await asyncio.sleep(0.5)
            log_file = log_service.resolve_log_file()
            if not log_file or not log_file.exists():
                continue
            cur_size = log_file.stat().st_size
            if cur_size < last_offset:
                last_offset = 0
            if cur_size > last_offset:
                with open(log_file, "r", encoding="utf-8", errors="ignore") as f:
                    f.seek(last_offset)
                    chunk = f.read()
                    last_offset = f.tell()
                new_lines = [ln for ln in chunk.splitlines() if ln.strip()]
                if new_lines:
                    await websocket.send_json({"type": "append", "lines": new_lines})
    except WebSocketDisconnect:
        pass
