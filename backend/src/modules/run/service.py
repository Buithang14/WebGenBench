"""Run Inspector, artifact sync, and single-run automation orchestration."""

import datetime
import json
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from common.config import CONFIGS_DIR, load_settings, load_tools
from common.config.paths import REPO_ROOT
from common.database import DatabaseSessionManager
from common.exceptions import PathSecurityError, ResourceNotFoundError
from common.logging import logger, run_log_context
from common.schemas import safe_resolve_under, sanitize_for_json, to_asset_url
from engines.evaluator.artifact_collector import ArtifactCollector
from engines.ide_automation import CompletionDetector, create_ide_adapter
from modules.prompt.service import load_task
from modules.run.repository import RunRepository


def _guess_language(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in (".html", ".htm"):
        return "html"
    if ext == ".css":
        return "css"
    if ext in (".js", ".mjs"):
        return "javascript"
    if ext == ".ts":
        return "typescript"
    if ext == ".json":
        return "json"
    return "text"


class RunService:
    """Nghiệp vụ truy vết kết quả Run, mã nguồn dự án sinh ra và đồng bộ từ ổ đĩa."""

    def __init__(self, db_manager: DatabaseSessionManager, base_dir: Optional[Path] = None):
        self.db_manager = db_manager
        self.base_dir = Path(base_dir) if base_dir else REPO_ROOT
        self.repo = RunRepository(db_manager, base_dir=self.base_dir)

    def sync_run_from_disk(
        self,
        run_id: str,
        experiment_id: Optional[int] = None,
        base_outputs_dir: Optional[Path] = None,
    ) -> Dict[str, Any]:
        return self.repo.sync_run_from_disk(
            run_id=run_id,
            experiment_id=experiment_id,
            base_outputs_dir=base_outputs_dir,
        )

    def sync_missing_outputs(self, outputs_dir: Optional[Path] = None) -> int:
        resolved_outputs = Path(outputs_dir) if outputs_dir else (self.base_dir / "outputs")
        if not resolved_outputs.exists():
            return 0
        existing_ids = {r["run_id"] for r in self.repo.list_all_runs()}
        synced = 0
        for run_dir in resolved_outputs.iterdir():
            if run_dir.is_dir() and (run_dir / "run_metadata.json").exists() and run_dir.name not in existing_ids:
                try:
                    self.repo.sync_run_from_disk(run_dir.name, base_outputs_dir=resolved_outputs)
                    synced += 1
                except Exception as exc:
                    logger.warning(f"Không thể sync thư mục '{run_dir.name}': {exc}")
        return synced

    def list_runs(
        self,
        *,
        ide: Optional[str] = None,
        task_id: Optional[str] = None,
        condition: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        runs = self.repo.list_all_runs()
        filtered = []
        for item in runs:
            if ide and (item.get("ide_name") or "").lower() != ide.lower():
                continue
            if task_id and (item.get("task_id") or "").upper() != task_id.upper():
                continue
            if condition and (item.get("prompt_condition") or "").lower() != condition.lower():
                continue
            if status and (item.get("status") or "").upper() != status.upper():
                continue
            filtered.append(item)
        return sanitize_for_json(filtered)

    def get_run_detail(self, run_id: str) -> Dict[str, Any]:
        try:
            trace = self.repo.get_run_full_trace(run_id)
        except KeyError as exc:
            raise ResourceNotFoundError(str(exc)) from exc

        ref_image_url = None
        ref_image_name = None
        task_id = trace["run"].get("task_id")
        if task_id:
            try:
                task_data = load_task(task_id, base_dir=self.base_dir)
                if task_data.reference_image_path.exists():
                    ref_image_url = to_asset_url(task_data.meta.reference_image, base_dir=self.base_dir)
                    ref_image_name = task_data.reference_image_path.name
            except Exception:
                pass

        enriched_shots = []
        for sc in trace.get("screenshots", []):
            img_rel = sc.get("image_path", "")
            abs_img = (self.base_dir / img_rel) if not Path(img_rel).is_absolute() else Path(img_rel)
            enriched_shots.append(
                {
                    **sc,
                    "image_url": to_asset_url(img_rel, base_dir=self.base_dir),
                    "exists": abs_img.exists(),
                }
            )

        runtime_errors = {
            "console_errors": [],
            "page_errors": [],
            "failed_requests": [],
            "console_warnings": [],
        }
        has_render_report = False
        render_report_path = self.base_dir / "outputs" / run_id / "render_report.json"
        if render_report_path.exists():
            try:
                rep = json.loads(render_report_path.read_text(encoding="utf-8"))
                has_render_report = True
                errs = rep.get("runtime_errors", {})
                runtime_errors = {
                    "console_errors": errs.get("console_errors", []),
                    "page_errors": errs.get("page_errors", []),
                    "failed_requests": errs.get("failed_requests", []),
                    "console_warnings": errs.get("console_warnings", []),
                }
            except Exception as exc:
                logger.warning(f"Lỗi đọc render_report.json cho '{run_id}': {exc}")

        return sanitize_for_json(
            {
                **trace,
                "screenshots": enriched_shots,
                "reference_image_url": ref_image_url,
                "reference_image_name": ref_image_name,
                "has_render_report": has_render_report,
                "runtime_errors": runtime_errors,
            }
        )

    def list_run_files(self, run_id: str) -> List[Dict[str, Any]]:
        proj_dir = (self.base_dir / "outputs" / run_id / "project").resolve()
        if not proj_dir.exists():
            raise ResourceNotFoundError(f"Thư mục project của '{run_id}' không tồn tại.")

        expected_order = ["index.html", "style.css", "script.js"]
        all_files = sorted(
            [p for p in proj_dir.rglob("*") if p.is_file()],
            key=lambda p: p.relative_to(proj_dir).as_posix(),
        )
        ordered_files = sorted(
            all_files,
            key=lambda p: (
                expected_order.index(p.name) if p.relative_to(proj_dir).as_posix() in expected_order else len(expected_order),
                p.relative_to(proj_dir).as_posix(),
            ),
        )

        items: List[Dict[str, Any]] = []
        for path in ordered_files:
            rel = path.relative_to(proj_dir).as_posix()
            content = path.read_text(encoding="utf-8", errors="ignore")
            items.append(
                {
                    "path": rel,
                    "name": path.name,
                    "language": _guess_language(path),
                    "size_bytes": path.stat().st_size,
                    "lines": len(content.splitlines()),
                }
            )
        return items

    def read_run_file(self, run_id: str, file_path: str) -> Dict[str, Any]:
        proj_dir = (self.base_dir / "outputs" / run_id / "project").resolve()
        if not proj_dir.exists():
            raise ResourceNotFoundError(f"Thư mục project của '{run_id}' không tồn tại.")

        try:
            target = safe_resolve_under(proj_dir, file_path)
        except ValueError as exc:
            raise PathSecurityError(str(exc)) from exc

        if not target.is_file():
            raise ResourceNotFoundError(f"Không tìm thấy tệp '{file_path}'.")

        content = target.read_text(encoding="utf-8", errors="ignore")
        return {
            "path": target.relative_to(proj_dir).as_posix(),
            "name": target.name,
            "language": _guess_language(target),
            "size_bytes": target.stat().st_size,
            "lines": len(content.splitlines()),
            "content": content,
        }


def execute_single_run(
    ide_name: str,
    task_id: str,
    condition: str = "text_only",
    run_id: Optional[str] = None,
    timeout_seconds: Optional[int] = None,
    quiet_period_seconds: Optional[int] = None,
    *,
    base_dir: Optional[Path] = None,
    config_dir: Optional[Path] = None,
    db_manager: Optional[DatabaseSessionManager] = None,
    stop_event: Optional[threading.Event] = None,
) -> Dict[str, Any]:
    """Thực thi một Vertical Slice tự động trên IDE Desktop với cơ chế dọn dẹp try...finally."""
    root = Path(base_dir) if base_dir else REPO_ROOT
    cfg_dir = Path(config_dir) if config_dir else CONFIGS_DIR
    ide_key = ide_name.strip().lower()
    settings = load_settings(config_dir=cfg_dir)
    tools_cfg = load_tools(config_dir=cfg_dir)
    tool_info = tools_cfg.tools.get(ide_key)

    effective_timeout = timeout_seconds if timeout_seconds is not None else settings.timing.timeout_seconds
    effective_quiet = (
        quiet_period_seconds if quiet_period_seconds is not None else settings.timing.quiet_period_seconds
    )

    start_time_iso = datetime.datetime.now().isoformat()
    start_ts = time.time()
    effective_run_id = run_id or f"{ide_key}_{task_id}_{condition}_{int(start_ts)}"

    with run_log_context(effective_run_id, ide_key):
        logger.info(f"========== BẮT ĐẦU VERTICAL SLICE RUN: [{effective_run_id}] ==========")
        logger.info(
            f"IDE: {ide_key.upper()} | Task: {task_id} | Condition: {condition} "
            f"| Timeout: {effective_timeout}s | Quiet: {effective_quiet}s"
        )

        task_data = load_task(task_id, base_dir=root)
        prompt_text = task_data.prompt_text
        image_path: Optional[Path] = None

        if condition == "text_image":
            ref_img = root / task_data.meta.reference_image
            if ref_img.exists():
                image_path = ref_img
                logger.info(f"Đã nạp ảnh thiết kế tham chiếu: {image_path}")
            else:
                logger.warning(f"Không tìm thấy ảnh tham chiếu tại: {ref_img}")

        adapter = create_ide_adapter(ide_key, settings=settings)
        workspace_dir = (root / "workspace" / "current_run").resolve()
        adapter.prepare_workspace(workspace_dir)

        completion_result: Dict[str, Any] = {
            "status": "FAILED",
            "duration_seconds": 0.0,
            "files_detected": [],
            "error_message": None,
        }

        try:
            if stop_event is not None and stop_event.is_set():
                raise RuntimeError("Nhiệm vụ đã bị hủy trước khi khởi chạy IDE.")

            logger.info(f"Đang khởi chạy {ide_key.upper()}...")
            if not adapter.launch_ide(workspace_dir):
                raise RuntimeError(f"Khởi chạy {ide_key.upper()} thất bại!")

            if not adapter.connect_window(timeout=25):
                raise RuntimeError(f"Không thể kết nối tới cửa sổ {ide_key.upper()}!")

            adapter.focus_and_maximize()
            time.sleep(1.0)

            logger.info("Đang nạp prompt vào AI Agent...")
            if not adapter.submit_prompt(prompt_text=prompt_text, image_path=image_path):
                raise RuntimeError("Gửi prompt tới Agent thất bại!")

            logger.info("Kích hoạt Completion Detector...")
            detector = CompletionDetector()
            completion_result = detector.wait_for_completion(
                adapter=adapter,
                workspace_dir=workspace_dir,
                timeout_seconds=effective_timeout,
                quiet_period_seconds=effective_quiet,
                stop_event=stop_event,
            )

            adapter.accept_changes_if_any()
        except Exception as exc:
            logger.error(f"Lỗi trong quá trình thực thi: {exc}")
            completion_result["status"] = "ABORTED" if (stop_event and stop_event.is_set()) else "ERROR"
            completion_result["error_message"] = str(exc)
        finally:
            try:
                adapter.close_ide()
            except Exception as close_exc:
                logger.warning(f"Lỗi khi đóng IDE {ide_key}: {close_exc}")

        collector = ArtifactCollector(base_output_dir=root / "outputs")
        total_duration = round(time.time() - start_ts, 2)
        meta = {
            "run_id": effective_run_id,
            "ide": ide_key,
            "agent": tool_info.agent_name if tool_info else f"{ide_key}_agent",
            "model": tool_info.fixed_model if tool_info else "auto",
            "task_id": task_id,
            "condition": condition,
            "start_time": start_time_iso,
            "duration_seconds": completion_result.get("duration_seconds", total_duration),
            "status": completion_result.get("status", "UNKNOWN"),
            "error_message": completion_result.get("error_message"),
            "prompt": prompt_text,
        }

        collector.collect_run_artifacts(
            run_id=effective_run_id,
            workspace_dir=workspace_dir,
            metadata=meta,
        )

        try:
            manager = db_manager or DatabaseSessionManager(root / "storage" / "webgenbench.db")
            manager.create_all_tables()
            RunService(manager, base_dir=root).sync_run_from_disk(
                run_id=effective_run_id,
                base_outputs_dir=root / "outputs",
            )
        except Exception as exc:
            logger.warning(f"Không thể tự động đồng bộ [{effective_run_id}] vào SQLite: {exc}")

        logger.info(
            f"========== KẾT THÚC RUN: [{effective_run_id}] - TRẠNG THÁI: {meta['status']} =========="
        )
        return meta
