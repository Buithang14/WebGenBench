"""Benchmark matrix generation, batch runner, and thread-safe JobManager with AutomationLock."""

import asyncio
import datetime
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set

from PIL import Image, ImageGrab
from pydantic import BaseModel

from common.config import CONFIGS_DIR, LOGS_DIR, REPO_ROOT, SettingsConfig, load_all_configs, load_settings, load_tools
from common.database import DatabaseSessionManager
from common.exceptions import DomainValidationError, JobBusyError, ResourceNotFoundError
from common.logging import logger
from common.schemas import sanitize_for_json
from engines.browser_render import BrowserRenderer
from engines.ide_automation import create_ide_adapter
from modules.benchmark.repository import ExperimentRepository
from modules.benchmark.schemas import BatchRunRequest, GenerateMatrixRequest, SingleRunRequest
from modules.evaluation.service import EvaluationService, assign_blind_codes
from modules.prompt.service import PromptService, list_available_tasks, load_task
from modules.run.service import execute_single_run

DEFAULT_CONDITIONS = ["text_only", "text_image"]


def generate_experiment_matrix(
    experiment_id: str = "exp_main_144",
    repetitions: int = 3,
    seed: int = 42,
    overwrite: bool = False,
    db_manager: Optional[DatabaseSessionManager] = None,
    ides: Optional[List[str]] = None,
    tasks: Optional[List[str]] = None,
    conditions: Optional[List[str]] = None,
    base_dir: Optional[Path] = None,
    config_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Sinh ma trận thực nghiệm (mặc định 3x8x2x3 = 144 lượt chạy) vào SQLite."""
    if repetitions <= 0:
        raise ValueError("Số lần lặp (repetitions) phải lớn hơn 0.")

    root = Path(base_dir) if base_dir else REPO_ROOT
    cfg_dir = Path(config_dir) if config_dir else CONFIGS_DIR
    app_cfg = load_all_configs(config_dir=cfg_dir)
    tools_map = app_cfg.tools.tools

    target_ides = [i.lower() for i in (ides or list(tools_map.keys()))]
    target_tasks = list(tasks) if tasks is not None else list_available_tasks(root / "tasks")
    target_conditions = list(conditions) if conditions is not None else list(DEFAULT_CONDITIONS)

    if not target_ides:
        raise ValueError("Danh sách IDE không được rỗng.")
    if not target_tasks:
        raise ValueError("Danh sách bài tập (tasks) không được rỗng.")

    task_prompts: Dict[str, str] = {}
    for tid in target_tasks:
        try:
            task_prompts[tid] = load_task(tid, base_dir=root).prompt_text
        except Exception as exc:
            logger.warning(f"Không thể đọc prompt của task '{tid}': {exc}")
            task_prompts[tid] = ""

    planned_records: List[Dict[str, Any]] = []
    for ide in target_ides:
        tool_info = tools_map.get(ide)
        agent_name = tool_info.agent_name if tool_info else f"{ide}_agent"
        model_name = tool_info.fixed_model if tool_info else "auto"
        ide_version = getattr(tool_info, "ide_version", None) if tool_info else None

        for tid in target_tasks:
            for rep in range(1, repetitions + 1):
                for cond in target_conditions:
                    planned_records.append(
                        {
                            "run_id": f"{experiment_id}__{ide}__{tid}__{cond}__r{rep}",
                            "ide_name": ide,
                            "agent_name": agent_name,
                            "model_name": model_name,
                            "ide_version": ide_version,
                            "task_id": tid,
                            "prompt_condition": cond,
                            "repetition_num": rep,
                            "prompt_used": task_prompts.get(tid, ""),
                            "status": "PENDING",
                        }
                    )

    assign_blind_codes(planned_records, seed=seed)
    total_planned = len(planned_records)

    config_snapshot = {
        "experiment_id": experiment_id,
        "ides": target_ides,
        "tasks": target_tasks,
        "conditions": target_conditions,
        "repetitions": repetitions,
        "seed": seed,
        "total_runs": total_planned,
        "timing": app_cfg.settings.timing.model_dump(),
        "viewports": app_cfg.settings.viewports,
        "weights": app_cfg.scoring.weights.model_dump(),
        "tools": {k: v.model_dump() for k, v in tools_map.items() if k in target_ides},
    }

    manager = db_manager or DatabaseSessionManager(root / "storage" / "webgenbench.db")
    manager.create_all_tables()
    PromptService(manager, base_dir=root).sync_all_tasks_from_disk()

    description = (
        f"Ma trận thực nghiệm {len(target_ides)} IDEs × {len(target_tasks)} Tasks × "
        f"{len(target_conditions)} Conditions × {repetitions} Reps = {total_planned} lượt chạy"
    )
    repo = ExperimentRepository(manager)
    upsert_stats = repo.upsert_matrix(
        experiment_id=experiment_id,
        description=description,
        config_snapshot=config_snapshot,
        planned_records=planned_records,
        overwrite=overwrite,
    )

    breakdown_by_ide: Dict[str, int] = {}
    breakdown_by_condition: Dict[str, int] = {}
    breakdown_by_task: Dict[str, int] = {}
    for rec in planned_records:
        breakdown_by_ide[rec["ide_name"]] = breakdown_by_ide.get(rec["ide_name"], 0) + 1
        breakdown_by_condition[rec["prompt_condition"]] = breakdown_by_condition.get(rec["prompt_condition"], 0) + 1
        breakdown_by_task[rec["task_id"]] = breakdown_by_task.get(rec["task_id"], 0) + 1

    logger.success(
        f"Ma trận '{experiment_id}': tổng {total_planned} lượt "
        f"(tạo mới: {upsert_stats['created_count']}, giữ nguyên: {upsert_stats['skipped_existing_count']}, "
        f"ghi đè: {upsert_stats['overwritten_count']})."
    )

    return {
        "experiment_id": experiment_id,
        "experiment_db_id": upsert_stats["experiment_db_id"],
        "total_planned": total_planned,
        "created_count": upsert_stats["created_count"],
        "skipped_existing_count": upsert_stats["skipped_existing_count"],
        "overwritten_count": upsert_stats["overwritten_count"],
        "ides": target_ides,
        "tasks": target_tasks,
        "conditions": target_conditions,
        "repetitions": repetitions,
        "seed": seed,
        "breakdown_by_ide": breakdown_by_ide,
        "breakdown_by_condition": breakdown_by_condition,
        "breakdown_by_task": breakdown_by_task,
        "sample_blind_codes": [r["blind_code"] for r in planned_records[:5]],
    }


class BatchRunner:
    """Lớp tương thích quản lý ma trận kế hoạch thí nghiệm dạng danh sách."""

    def __init__(
        self,
        repetitions: int = 3,
        db_manager: Optional[DatabaseSessionManager] = None,
        base_dir: Optional[Path] = None,
        config_dir: Optional[Path] = None,
    ):
        self.repetitions = repetitions
        self.base_dir = Path(base_dir) if base_dir else REPO_ROOT
        self.config_dir = Path(config_dir) if config_dir else CONFIGS_DIR
        self.db_manager = db_manager or DatabaseSessionManager(self.base_dir / "storage" / "webgenbench.db")
        self.repo = ExperimentRepository(self.db_manager)

    def generate_full_matrix(
        self,
        ides: Optional[List[str]] = None,
        tasks: Optional[List[str]] = None,
        conditions: Optional[List[str]] = None,
        repetitions: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        tools_cfg = load_tools(config_dir=self.config_dir)
        target_ides = ides or list(tools_cfg.tools.keys())
        target_tasks = tasks or list_available_tasks(self.base_dir / "tasks")
        target_conditions = conditions or list(DEFAULT_CONDITIONS)
        n_reps = repetitions or self.repetitions

        matrix: List[Dict[str, Any]] = []
        for ide in target_ides:
            for task_id in target_tasks:
                for cond in target_conditions:
                    for rep in range(1, n_reps + 1):
                        matrix.append(
                            {
                                "run_id": f"{ide}_{task_id}_{cond}_rep{rep}",
                                "ide_name": ide,
                                "task_id": task_id,
                                "prompt_condition": cond,
                                "repetition": rep,
                            }
                        )
        return matrix

    def get_matrix_progress(self, matrix: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        if matrix is None:
            matrix = self.generate_full_matrix()

        run_map = self.repo.get_all_runs_map()
        completed: List[Dict[str, Any]] = []
        failed: List[Dict[str, Any]] = []
        pending: List[Dict[str, Any]] = []

        for item in matrix:
            db_run = run_map.get(item["run_id"])
            if db_run:
                enriched = {**item, "status": db_run.status, "duration": db_run.duration_seconds}
                if db_run.status == "SUCCESS":
                    completed.append(enriched)
                else:
                    failed.append(enriched)
            else:
                pending.append({**item, "status": "PENDING", "duration": 0.0})

        total = len(matrix)
        pct_done = round(len(completed) / total * 100, 1) if total > 0 else 0.0
        return {
            "total_planned": total,
            "completed_count": len(completed),
            "failed_count": len(failed),
            "pending_count": len(pending),
            "progress_percent": pct_done,
            "completed": completed,
            "failed": failed,
            "pending": pending,
        }


class BatchExperimentRunner:
    """Điều phối lô thực nghiệm tuần tự theo từng IDE, hỗ trợ Resume, Retry và Cooldown."""

    _CONDITION_ORDER = {"text_only": 0, "text_image": 1}

    def __init__(
        self,
        experiment_id: str = "exp_main_144",
        db_manager: Optional[DatabaseSessionManager] = None,
        settings: Optional[SettingsConfig] = None,
        run_executor: Optional[Callable[..., Dict[str, Any]]] = None,
        evaluator_fn: Optional[Callable[..., Any]] = None,
        base_dir: Optional[Path] = None,
        config_dir: Optional[Path] = None,
    ):
        self.experiment_id = experiment_id
        self.base_dir = Path(base_dir) if base_dir else REPO_ROOT
        self.config_dir = Path(config_dir) if config_dir else CONFIGS_DIR
        self.db_manager = db_manager or DatabaseSessionManager(self.base_dir / "storage" / "webgenbench.db")
        self.repo = ExperimentRepository(self.db_manager)
        self.settings = settings or load_settings(config_dir=self.config_dir)
        self.tools_cfg = load_tools(config_dir=self.config_dir)
        self._run_executor = run_executor
        self._evaluator_fn = evaluator_fn

    def _ide_sort_key(self, ide_name: str) -> int:
        ide_order = list(self.tools_cfg.tools.keys())
        low = (ide_name or "").lower()
        return ide_order.index(low) if low in ide_order else len(ide_order)

    @staticmethod
    def list_experiments(db_manager: Optional[DatabaseSessionManager] = None) -> List[Dict[str, Any]]:
        manager = db_manager or DatabaseSessionManager()
        manager.create_all_tables()
        return ExperimentRepository(manager).list_experiments()

    def get_status_summary(
        self,
        ide_filter: Optional[str] = None,
        task_filter: Optional[str] = None,
    ) -> Dict[str, Any]:
        self.db_manager.create_all_tables()
        exp, runs = self.repo.get_experiment_and_runs(
            self.experiment_id,
            ide_filter=ide_filter,
            task_filter=task_filter,
        )
        runs.sort(
            key=lambda r: (
                self._ide_sort_key(r.ide_name),
                r.task_id,
                r.repetition_num or 1,
                self._CONDITION_ORDER.get(r.prompt_condition, 99),
            )
        )

        counts = {"PENDING": 0, "RUNNING": 0, "SUCCESS": 0, "TIMEOUT": 0, "FAILED": 0}
        by_ide: Dict[str, Dict[str, Any]] = {}
        run_rows: List[Dict[str, Any]] = []

        for r in runs:
            norm_status = r.status if r.status in counts else ("FAILED" if r.status == "ERROR" else "PENDING")
            counts[norm_status] += 1

            if r.ide_name not in by_ide:
                by_ide[r.ide_name] = {
                    "total": 0,
                    "PENDING": 0,
                    "RUNNING": 0,
                    "SUCCESS": 0,
                    "TIMEOUT": 0,
                    "FAILED": 0,
                    "completion_percent": 0.0,
                }
            by_ide[r.ide_name]["total"] += 1
            by_ide[r.ide_name][norm_status] += 1

            run_rows.append(
                {
                    "run_id": r.id,
                    "blind_code": r.blind_code or "",
                    "ide_name": r.ide_name,
                    "task_id": r.task_id,
                    "prompt_condition": r.prompt_condition,
                    "repetition_num": r.repetition_num,
                    "status": norm_status,
                    "duration_seconds": round(float(r.duration_seconds or 0.0), 2),
                    "total_score": round(r.score.weighted_total_score, 2) if r.score else None,
                    "error_message": r.error_message,
                    "start_time": r.start_time,
                }
            )

        for stats in by_ide.values():
            t = stats["total"]
            stats["completion_percent"] = round(stats["SUCCESS"] / t * 100, 1) if t > 0 else 0.0

        total = len(runs)
        pct = round(counts["SUCCESS"] / total * 100, 1) if total > 0 else 0.0
        return {
            "experiment_id": exp.name,
            "experiment_db_id": exp.id,
            "experiment_status": exp.status,
            "description": exp.description,
            "total": total,
            "counts": counts,
            "completion_percent": pct,
            "by_ide": by_ide,
            "runs": run_rows,
        }

    def get_pending_runs(
        self,
        ide_filter: Optional[str] = None,
        task_filter: Optional[str] = None,
        retry_failed: bool = False,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        self.db_manager.create_all_tables()
        allowed_statuses = {"PENDING"}
        if retry_failed:
            allowed_statuses.update({"FAILED", "TIMEOUT", "ERROR"})

        exp, all_runs = self.repo.get_experiment_and_runs(
            self.experiment_id,
            ide_filter=ide_filter,
            task_filter=task_filter,
        )
        matched = [r for r in all_runs if r.status in allowed_statuses]
        matched.sort(
            key=lambda r: (
                self._ide_sort_key(r.ide_name),
                r.task_id,
                r.repetition_num or 1,
                self._CONDITION_ORDER.get(r.prompt_condition, 99),
                r.id,
            )
        )
        selected = matched[:limit] if (limit is not None and limit > 0) else matched
        return [
            {
                "run_id": r.id,
                "experiment_db_id": exp.id,
                "ide_name": r.ide_name,
                "task_id": r.task_id,
                "prompt_condition": r.prompt_condition,
                "repetition_num": r.repetition_num,
                "blind_code": r.blind_code,
                "previous_status": r.status,
            }
            for r in selected
        ]

    @staticmethod
    def _capture_error_screenshot(run_id: str) -> Optional[Path]:
        log_dir = LOGS_DIR
        log_dir.mkdir(parents=True, exist_ok=True)
        out_path = log_dir / f"batch_error_{run_id}.png"
        try:
            shot = ImageGrab.grab()
            shot.save(str(out_path))
            return out_path
        except Exception:
            try:
                Image.new("RGB", (640, 360), color="#1E1E1E").save(str(out_path))
                return out_path
            except Exception:
                return None

    def _cleanup_lingering_ide(self, ide_name: str) -> None:
        try:
            adapter = create_ide_adapter(ide_name, settings=self.settings)
            if adapter.connect_window(timeout=2):
                adapter.close_ide()
                logger.info(f"Đã dọn dẹp cửa sổ {ide_name.upper()} còn treo sau lỗi.")
        except Exception:
            pass

    @staticmethod
    def _sleep_cooldown(seconds: int, stop_event: Optional[threading.Event] = None) -> None:
        if seconds <= 0:
            return
        logger.info(f"Nghỉ cooldown {seconds}s giữa các lượt chạy để giải phóng RAM/CPU...")
        remaining = float(seconds)
        while remaining > 0:
            if stop_event is not None and stop_event.is_set():
                raise KeyboardInterrupt("Batch execution stopped by stop_event during cooldown")
            step = min(1.0, remaining)
            time.sleep(step)
            remaining -= step

    def run_batch(
        self,
        ide_filter: Optional[str] = None,
        task_filter: Optional[str] = None,
        limit: Optional[int] = None,
        retry_failed: bool = False,
        cooldown_seconds: Optional[int] = None,
        progress_callback: Optional[Callable[[int, int, Dict[str, Any]], None]] = None,
        stop_event: Optional[threading.Event] = None,
        max_consecutive_ide_failures: int = 3,
    ) -> Dict[str, Any]:
        effective_cooldown = (
            cooldown_seconds if cooldown_seconds is not None else self.settings.timing.cooldown_seconds
        )
        effective_timeout = self.settings.timing.timeout_seconds
        effective_quiet = self.settings.timing.quiet_period_seconds

        queue = self.get_pending_runs(
            ide_filter=ide_filter,
            task_filter=task_filter,
            retry_failed=retry_failed,
            limit=limit,
        )

        if not queue:
            self.repo.refresh_experiment_status(self.experiment_id)
            return {
                "experiment_id": self.experiment_id,
                "planned_in_batch": 0,
                "processed": 0,
                "succeeded": 0,
                "failed": 0,
                "timeout": 0,
                "interrupted": False,
                "results": [],
            }

        logger.info(
            f"========== BẮT ĐẦU BATCH RUN: [{self.experiment_id}] "
            f"({len(queue)} lượt | cooldown={effective_cooldown}s | timeout={effective_timeout}s) =========="
        )
        self.repo.refresh_experiment_status(self.experiment_id, forced_status="RUNNING")

        eval_service = EvaluationService(self.db_manager, base_dir=self.base_dir, config_dir=self.config_dir)
        succeeded = 0
        failed = 0
        timeout_cnt = 0
        interrupted = False
        results: List[Dict[str, Any]] = []
        consecutive_failures_by_ide: Dict[str, int] = {}
        tripped_ides: set[str] = set()
        current_run_id: Optional[str] = None
        current_ide: Optional[str] = None

        try:
            for idx, item in enumerate(queue, 1):
                if stop_event is not None and stop_event.is_set():
                    raise KeyboardInterrupt("Batch execution stopped by stop_event")

                run_id = item["run_id"]
                ide_name = item["ide_name"]
                if ide_name in tripped_ides:
                    logger.warning(
                        f"[{idx}/{len(queue)}] Bỏ qua {run_id} vì IDE '{ide_name.upper()}' "
                        f"đã kích hoạt ngắt mạch an toàn (Circuit Breaker)."
                    )
                    continue
                task_id = item["task_id"]
                condition = item["prompt_condition"]
                blind_code = item["blind_code"]
                current_run_id = run_id
                current_ide = ide_name

                start_iso = datetime.datetime.now().isoformat()
                run_start_ts = time.time()
                self.repo.update_run_state(
                    run_id,
                    status="RUNNING",
                    error_message=None,
                    start_time=start_iso,
                )

                run_outcome: Dict[str, Any] = {
                    "run_id": run_id,
                    "blind_code": blind_code,
                    "ide_name": ide_name,
                    "task_id": task_id,
                    "prompt_condition": condition,
                    "status": "FAILED",
                    "duration_seconds": 0.0,
                    "total_score": None,
                    "error_message": None,
                }

                try:
                    if self._run_executor is not None:
                        exec_res = self._run_executor(
                            ide_name=ide_name,
                            task_id=task_id,
                            condition=condition,
                            run_id=run_id,
                            timeout_seconds=effective_timeout,
                            quiet_period_seconds=effective_quiet,
                        )
                    else:
                        exec_res = execute_single_run(
                            ide_name=ide_name,
                            task_id=task_id,
                            condition=condition,
                            run_id=run_id,
                            timeout_seconds=effective_timeout,
                            quiet_period_seconds=effective_quiet,
                            base_dir=self.base_dir,
                            config_dir=self.config_dir,
                            db_manager=self.db_manager,
                            stop_event=stop_event,
                        )

                    exec_status = (exec_res or {}).get("status", "FAILED")
                    exec_duration = float(
                        (exec_res or {}).get("duration_seconds", round(time.time() - run_start_ts, 2))
                    )
                    exec_error = (exec_res or {}).get("error_message")

                    if exec_status == "SUCCESS":
                        if self._evaluator_fn is not None:
                            eval_raw = self._evaluator_fn(run_id=run_id, task_id=task_id)
                        else:
                            eval_raw = eval_service.evaluate_run_and_sync(run_id=run_id, auto_render=True)
                        eval_dict = eval_raw.model_dump() if isinstance(eval_raw, BaseModel) else (eval_raw or {})
                        total_score = eval_dict.get("total_score")

                        self.repo.update_run_state(
                            run_id,
                            status="SUCCESS",
                            error_message=None,
                            duration_seconds=exec_duration,
                            start_time=start_iso,
                        )
                        succeeded += 1
                        run_outcome["status"] = "SUCCESS"
                        run_outcome["duration_seconds"] = round(exec_duration, 2)
                        run_outcome["total_score"] = total_score
                    elif exec_status == "TIMEOUT":
                        self.repo.update_run_state(
                            run_id,
                            status="TIMEOUT",
                            error_message=exec_error or f"Timeout {effective_timeout}s exceeded.",
                            duration_seconds=exec_duration,
                            start_time=start_iso,
                        )
                        timeout_cnt += 1
                        run_outcome["status"] = "TIMEOUT"
                        run_outcome["duration_seconds"] = round(exec_duration, 2)
                        run_outcome["error_message"] = exec_error
                    else:
                        self.repo.update_run_state(
                            run_id,
                            status="FAILED",
                            error_message=exec_error or f"Run ended with status={exec_status}",
                            duration_seconds=exec_duration,
                            start_time=start_iso,
                        )
                        failed += 1
                        run_outcome["status"] = "FAILED"
                        run_outcome["duration_seconds"] = round(exec_duration, 2)
                        run_outcome["error_message"] = exec_error

                except KeyboardInterrupt:
                    raise
                except Exception as exc:
                    elapsed = round(time.time() - run_start_ts, 2)
                    logger.error(f"[{idx}/{len(queue)}] Ngoại lệ không mong muốn ở {run_id}: {exc}")
                    if self._run_executor is None:
                        self._capture_error_screenshot(run_id)
                        self._cleanup_lingering_ide(ide_name)
                    self.repo.update_run_state(
                        run_id,
                        status="FAILED",
                        error_message=str(exc),
                        duration_seconds=elapsed,
                        start_time=start_iso,
                    )
                    failed += 1
                    run_outcome["status"] = "FAILED"
                    run_outcome["duration_seconds"] = elapsed
                    run_outcome["error_message"] = str(exc)

                results.append(run_outcome)
                current_run_id = None
                current_ide = None

                # Cập nhật bộ đếm Circuit Breaker theo từng IDE để không bật-tắt vô hạn gây treo máy
                if run_outcome["status"] == "FAILED":
                    consecutive_failures_by_ide[ide_name] = consecutive_failures_by_ide.get(ide_name, 0) + 1
                    if (
                        max_consecutive_ide_failures > 0
                        and consecutive_failures_by_ide[ide_name] >= max_consecutive_ide_failures
                    ):
                        tripped_ides.add(ide_name)
                        logger.error(
                            f"CIRCUIT BREAKER kích hoạt cho IDE '{ide_name.upper()}' sau "
                            f"{consecutive_failures_by_ide[ide_name]} lỗi FAILED liên tiếp! "
                            f"Tự động dừng các lượt còn lại của IDE này để tránh treo máy."
                        )
                else:
                    consecutive_failures_by_ide[ide_name] = 0

                if progress_callback is not None:
                    try:
                        progress_callback(idx, len(queue), run_outcome)
                    except Exception:
                        pass

                has_more_active = any(q["ide_name"] not in tripped_ides for q in queue[idx:])
                if idx < len(queue) and has_more_active:
                    self._sleep_cooldown(effective_cooldown, stop_event=stop_event)

        except KeyboardInterrupt:
            interrupted = True
            logger.warning("Nhận tín hiệu dừng an toàn! Đang lưu tiến độ hiện tại...")
            if current_run_id is not None:
                self.repo.update_run_state(
                    current_run_id,
                    status="PENDING",
                    error_message="Interrupted by user - ready to resume",
                )
            if current_ide is not None and self._run_executor is None:
                self._cleanup_lingering_ide(current_ide)
            self.repo.refresh_experiment_status(self.experiment_id, forced_status="PAUSED")
        else:
            self.repo.refresh_experiment_status(self.experiment_id)

        summary = {
            "experiment_id": self.experiment_id,
            "planned_in_batch": len(queue),
            "processed": len(results),
            "succeeded": succeeded,
            "failed": failed,
            "timeout": timeout_cnt,
            "interrupted": interrupted,
            "tripped_ides": sorted(tripped_ides),
            "results": results,
        }
        return summary


@dataclass
class JobRecord:
    job_id: str
    job_type: str
    status: str = "RUNNING"
    progress_percent: float = 0.0
    message: str = "Đang khởi tạo..."
    started_at: str = field(default_factory=lambda: datetime.datetime.now().isoformat())
    finished_at: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    events: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "job_id": self.job_id,
            "job_type": self.job_type,
            "status": self.status,
            "progress_percent": round(float(self.progress_percent), 1),
            "message": self.message,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "result": self.result,
            "error": self.error,
            "events": list(self.events[-50:]),
        }


class JobManager:
    """Bộ điều phối job đơn luồng bảo vệ Desktop Windows và phát sự kiện WebSocket."""

    def __init__(
        self,
        *,
        db_manager: Optional[DatabaseSessionManager] = None,
        base_dir: Optional[Path] = None,
        config_dir: Optional[Path] = None,
        run_executor: Optional[Callable[..., Dict[str, Any]]] = None,
        evaluator_fn: Optional[Callable[..., Any]] = None,
        renderer_factory: Optional[Callable[[], Any]] = None,
    ):
        self._lock = threading.Lock()
        self._state_lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="webgenbench_job")
        self._jobs: Dict[str, JobRecord] = {}
        self._stop_events: Dict[str, threading.Event] = {}
        self._active_job_id: Optional[str] = None
        self._latest_job_id: Optional[str] = None
        self._subscribers: Dict[str, Set[tuple[asyncio.AbstractEventLoop, asyncio.Queue]]] = {}

        self.base_dir = Path(base_dir) if base_dir else REPO_ROOT
        self.config_dir = Path(config_dir) if config_dir else CONFIGS_DIR
        self.db_manager = db_manager
        self._run_executor = run_executor
        self._evaluator_fn = evaluator_fn
        self._renderer_factory = renderer_factory

    def subscribe(self, job_id: str, loop: asyncio.AbstractEventLoop) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        with self._state_lock:
            self._subscribers.setdefault(job_id, set()).add((loop, q))
        return q

    def unsubscribe(self, job_id: str, loop: asyncio.AbstractEventLoop, q: asyncio.Queue) -> None:
        with self._state_lock:
            subs = self._subscribers.get(job_id)
            if subs:
                subs.discard((loop, q))
                if not subs:
                    self._subscribers.pop(job_id, None)

    def _broadcast(self, job_id: str, snapshot: Dict[str, Any]) -> None:
        with self._state_lock:
            subs = list(self._subscribers.get(job_id, set()))
        for loop, q in subs:
            try:
                loop.call_soon_threadsafe(q.put_nowait, snapshot)
            except Exception:
                pass

    def _update_job(
        self,
        job_id: str,
        *,
        status: Optional[str] = None,
        progress_percent: Optional[float] = None,
        message: Optional[str] = None,
        result: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
        event: Optional[Dict[str, Any]] = None,
        finished: bool = False,
    ) -> Dict[str, Any]:
        with self._state_lock:
            rec = self._jobs[job_id]
            if status is not None:
                rec.status = status
            if progress_percent is not None:
                rec.progress_percent = progress_percent
            if message is not None:
                rec.message = message
            if result is not None:
                rec.result = result
            if error is not None:
                rec.error = error
            if event is not None:
                rec.events.append({**event, "timestamp": datetime.datetime.now().isoformat()})
            if finished:
                rec.finished_at = datetime.datetime.now().isoformat()
                if self._active_job_id == job_id:
                    self._active_job_id = None
            snap = rec.to_dict()
        self._broadcast(job_id, snap)
        return snap

    def _acquire_or_raise(self, job_type: str, initial_message: str) -> tuple[str, threading.Event]:
        if not self._lock.acquire(blocking=False):
            raise JobBusyError(
                "Hệ thống đang thực thi một lượt chạy GUI Automation khác trên desktop Windows. "
                "Vui lòng chờ hoàn tất hoặc bấm Hủy lô trước khi chạy tiếp."
            )
        job_id = f"job_{uuid.uuid4().hex[:10]}"
        stop_ev = threading.Event()
        rec = JobRecord(job_id=job_id, job_type=job_type, message=initial_message)
        with self._state_lock:
            self._jobs[job_id] = rec
            self._stop_events[job_id] = stop_ev
            self._active_job_id = job_id
            self._latest_job_id = job_id
        return job_id, stop_ev

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._state_lock:
            rec = self._jobs.get(job_id)
            return rec.to_dict() if rec else None

    def get_active_summary(self) -> Dict[str, Any]:
        with self._state_lock:
            active = self._jobs.get(self._active_job_id) if self._active_job_id else None
            latest = self._jobs.get(self._latest_job_id) if self._latest_job_id else None
            return {
                "is_busy": active is not None,
                "active_job": active.to_dict() if active else None,
                "latest_job": latest.to_dict() if latest else None,
            }

    def cancel_job(self, job_id: str) -> Dict[str, Any]:
        with self._state_lock:
            rec = self._jobs.get(job_id)
            stop_ev = self._stop_events.get(job_id)
        if not rec:
            raise KeyError(f"Không tìm thấy job '{job_id}'.")
        if stop_ev is not None:
            stop_ev.set()
        return self._update_job(
            job_id,
            message="Đã gửi yêu cầu dừng an toàn sau khi hoàn tất lượt hiện tại...",
            event={"message": "Cancel requested by user"},
        )

    def _make_renderer(self) -> Any:
        if self._renderer_factory is not None:
            return self._renderer_factory()
        return BrowserRenderer(base_outputs_dir=self.base_dir / "outputs")

    def _evaluate_run(
        self,
        *,
        db_manager: DatabaseSessionManager,
        run_id: str,
        task_id: Optional[str],
    ) -> Dict[str, Any]:
        if self._evaluator_fn is not None:
            raw = self._evaluator_fn(run_id=run_id, task_id=task_id)
            from modules.run.service import RunService

            RunService(db_manager, base_dir=self.base_dir).sync_run_from_disk(
                run_id, base_outputs_dir=self.base_dir / "outputs"
            )
            return raw.model_dump() if isinstance(raw, BaseModel) else (raw or {})

        eval_svc = EvaluationService(db_manager, base_dir=self.base_dir, config_dir=self.config_dir)
        return eval_svc.evaluate_run_and_sync(run_id=run_id, auto_render=False).model_dump()

    def start_single_run(
        self,
        *,
        ide_name: str,
        task_id: str,
        condition: str,
        run_id: Optional[str],
        timeout_seconds: int,
        quiet_period_seconds: int,
        db_manager: DatabaseSessionManager,
    ) -> Dict[str, Any]:
        job_id, stop_ev = self._acquire_or_raise(
            "single_run",
            f"Đang khởi chạy {ide_name.upper()} cho bài tập {task_id}...",
        )

        def _worker():
            try:
                self._update_job(
                    job_id,
                    progress_percent=20,
                    message=f"Đang chạy GUI Automation trên {ide_name.upper()} ({task_id})...",
                    event={"run_id": run_id or "auto", "status": "RUNNING", "message": "Launching IDE"},
                )
                if self._run_executor is not None:
                    res = self._run_executor(
                        ide_name=ide_name,
                        task_id=task_id,
                        condition=condition,
                        run_id=run_id,
                        timeout_seconds=timeout_seconds,
                        quiet_period_seconds=quiet_period_seconds,
                    )
                else:
                    res = execute_single_run(
                        ide_name=ide_name,
                        task_id=task_id,
                        condition=condition,
                        run_id=run_id,
                        timeout_seconds=timeout_seconds,
                        quiet_period_seconds=quiet_period_seconds,
                        base_dir=self.base_dir,
                        config_dir=self.config_dir,
                        db_manager=db_manager,
                        stop_event=stop_ev,
                    )
                actual_run_id = res.get("run_id") or run_id or ""
                if res.get("status") != "SUCCESS":
                    final_st = "CANCELLED" if res.get("status") == "ABORTED" else "FAILED"
                    self._update_job(
                        job_id,
                        status=final_st,
                        progress_percent=100,
                        message=f"Sinh code kết thúc với trạng thái {res.get('status')}: {res.get('error_message')}",
                        result=res,
                        error=res.get("error_message") or res.get("status"),
                        event={"run_id": actual_run_id, "status": res.get("status")},
                        finished=True,
                    )
                    return

                self._update_job(
                    job_id,
                    progress_percent=65,
                    message=f"Sinh code xong ({res.get('duration_seconds')}s). Đang render Playwright 3 viewports...",
                    event={"run_id": actual_run_id, "status": "RENDERING"},
                )
                renderer = self._make_renderer()
                renderer.render_run(actual_run_id)

                self._update_job(
                    job_id,
                    progress_percent=85,
                    message="Đang chấm điểm 6 nhóm tiêu chí định lượng...",
                    event={"run_id": actual_run_id, "status": "EVALUATING"},
                )
                eval_report = self._evaluate_run(
                    db_manager=db_manager,
                    run_id=actual_run_id,
                    task_id=task_id,
                )

                self._update_job(
                    job_id,
                    status="COMPLETED",
                    progress_percent=100,
                    message=f"Hoàn tất [{actual_run_id}]! Điểm tổng: {eval_report.get('total_score', 0):.2f}/100",
                    result={"run_id": actual_run_id, "execution": res, "evaluation": eval_report},
                    event={"run_id": actual_run_id, "status": "SUCCESS"},
                    finished=True,
                )
            except Exception as exc:
                logger.error(f"Lỗi trong job single_run {job_id}: {exc}")
                self._update_job(
                    job_id,
                    status="FAILED",
                    progress_percent=100,
                    message=f"Lỗi thực thi: {exc}",
                    error=str(exc),
                    finished=True,
                )
            finally:
                self._lock.release()

        self._executor.submit(_worker)
        return self.get_job(job_id)  # type: ignore[return-value]

    def start_re_evaluate(
        self,
        *,
        run_id: str,
        task_id: Optional[str],
        db_manager: DatabaseSessionManager,
    ) -> Dict[str, Any]:
        job_id, _ = self._acquire_or_raise(
            "re_evaluate",
            f"Đang chấm điểm lại cho [{run_id}]...",
        )

        def _worker():
            try:
                self._update_job(job_id, progress_percent=35, message=f"Đang render lại Playwright cho [{run_id}]...")
                renderer = self._make_renderer()
                renderer.render_run(run_id)

                self._update_job(job_id, progress_percent=75, message=f"Đang chấm lại 6 tiêu chí cho [{run_id}]...")
                eval_res = self._evaluate_run(
                    db_manager=db_manager,
                    run_id=run_id,
                    task_id=task_id,
                )

                self._update_job(
                    job_id,
                    status="COMPLETED",
                    progress_percent=100,
                    message=f"Chấm điểm lại [{run_id}] thành công: {eval_res.get('total_score', 0):.2f}/100",
                    result=eval_res,
                    event={"run_id": run_id, "status": "SUCCESS"},
                    finished=True,
                )
            except Exception as exc:
                logger.error(f"Lỗi trong job re_evaluate {job_id}: {exc}")
                self._update_job(
                    job_id,
                    status="FAILED",
                    progress_percent=100,
                    message=f"Lỗi khi chấm điểm lại: {exc}",
                    error=str(exc),
                    finished=True,
                )
            finally:
                self._lock.release()

        self._executor.submit(_worker)
        return self.get_job(job_id)  # type: ignore[return-value]

    def start_batch_run(
        self,
        *,
        experiment_id: str,
        ide_filter: Optional[str],
        task_filter: Optional[str],
        limit: Optional[int],
        retry_failed: bool,
        cooldown_seconds: Optional[int],
        db_manager: DatabaseSessionManager,
    ) -> Dict[str, Any]:
        job_id, stop_ev = self._acquire_or_raise(
            "batch_run",
            f"Đang chuẩn bị hàng đợi chiến dịch [{experiment_id}]...",
        )

        def _worker():
            try:
                runner = BatchExperimentRunner(
                    experiment_id=experiment_id,
                    db_manager=db_manager,
                    run_executor=self._run_executor,
                    evaluator_fn=self._evaluator_fn,
                    base_dir=self.base_dir,
                    config_dir=self.config_dir,
                )

                def _on_progress(done_idx: int, total_in_batch: int, outcome: Dict[str, Any]):
                    pct = (done_idx / max(total_in_batch, 1)) * 100.0
                    self._update_job(
                        job_id,
                        progress_percent=pct,
                        message=(
                            f"Đã xử lý {done_idx}/{total_in_batch}: "
                            f"{outcome['run_id']} -> {outcome['status']}"
                        ),
                        event={
                            "done_idx": done_idx,
                            "total": total_in_batch,
                            "run_id": outcome.get("run_id"),
                            "status": outcome.get("status"),
                        },
                    )

                batch_res = runner.run_batch(
                    ide_filter=ide_filter,
                    task_filter=task_filter,
                    limit=limit,
                    retry_failed=retry_failed,
                    cooldown_seconds=cooldown_seconds,
                    progress_callback=_on_progress,
                    stop_event=stop_ev,
                )

                final_status = "CANCELLED" if batch_res.get("interrupted") else "COMPLETED"
                self._update_job(
                    job_id,
                    status=final_status,
                    progress_percent=100,
                    message=(
                        f"Hoàn tất phiên chạy: {batch_res['processed']}/{batch_res['planned_in_batch']} lượt "
                        f"(SUCCESS={batch_res['succeeded']}, TIMEOUT={batch_res['timeout']}, FAILED={batch_res['failed']})"
                    ),
                    result=batch_res,
                    finished=True,
                )
            except Exception as exc:
                logger.error(f"Lỗi trong job batch_run {job_id}: {exc}")
                self._update_job(
                    job_id,
                    status="FAILED",
                    progress_percent=100,
                    message=f"Lỗi khi chạy lô: {exc}",
                    error=str(exc),
                    finished=True,
                )
            finally:
                self._lock.release()

        self._executor.submit(_worker)
        return self.get_job(job_id)  # type: ignore[return-value]


class BenchmarkService:
    """Service mỏng cho Experiment Router gọi."""

    def __init__(
        self,
        db_manager: DatabaseSessionManager,
        job_manager: JobManager,
        base_dir: Optional[Path] = None,
        config_dir: Optional[Path] = None,
    ):
        self.db_manager = db_manager
        self.job_manager = job_manager
        self.base_dir = Path(base_dir) if base_dir else REPO_ROOT
        self.config_dir = Path(config_dir) if config_dir else CONFIGS_DIR

    def list_experiments(self) -> List[Dict[str, Any]]:
        return sanitize_for_json(BatchExperimentRunner.list_experiments(db_manager=self.db_manager))

    def generate_matrix(self, payload: GenerateMatrixRequest) -> Dict[str, Any]:
        try:
            res = generate_experiment_matrix(
                experiment_id=payload.experiment_id.strip(),
                repetitions=payload.repetitions,
                seed=payload.seed,
                overwrite=payload.overwrite,
                db_manager=self.db_manager,
                base_dir=self.base_dir,
                config_dir=self.config_dir,
            )
            return sanitize_for_json(res)
        except Exception as exc:
            raise DomainValidationError(str(exc)) from exc

    def get_experiment_status(
        self,
        experiment_id: str,
        *,
        ide: Optional[str] = None,
        task: Optional[str] = None,
    ) -> Dict[str, Any]:
        runner = BatchExperimentRunner(
            experiment_id=experiment_id,
            db_manager=self.db_manager,
            base_dir=self.base_dir,
            config_dir=self.config_dir,
        )
        try:
            return sanitize_for_json(runner.get_status_summary(ide_filter=ide, task_filter=task))
        except KeyError as exc:
            raise ResourceNotFoundError(str(exc)) from exc

    def get_active_job(self) -> Dict[str, Any]:
        return sanitize_for_json(self.job_manager.get_active_summary())

    def get_job_detail(self, job_id: str) -> Dict[str, Any]:
        job = self.job_manager.get_job(job_id)
        if not job:
            raise ResourceNotFoundError(f"Không tìm thấy job '{job_id}'.")
        return sanitize_for_json(job)

    def start_single_run(self, payload: SingleRunRequest) -> Dict[str, Any]:
        return sanitize_for_json(
            self.job_manager.start_single_run(
                ide_name=payload.ide_name,
                task_id=payload.task_id,
                condition=payload.condition,
                run_id=payload.run_id.strip() if payload.run_id and payload.run_id.strip() else None,
                timeout_seconds=payload.timeout_seconds,
                quiet_period_seconds=payload.quiet_period_seconds,
                db_manager=self.db_manager,
            )
        )

    def start_re_evaluate(self, run_id: str, task_id: Optional[str]) -> Dict[str, Any]:
        return sanitize_for_json(
            self.job_manager.start_re_evaluate(
                run_id=run_id,
                task_id=task_id,
                db_manager=self.db_manager,
            )
        )

    def start_batch_run(self, payload: BatchRunRequest) -> Dict[str, Any]:
        return sanitize_for_json(
            self.job_manager.start_batch_run(
                experiment_id=payload.experiment_id,
                ide_filter=payload.ide_filter,
                task_filter=payload.task_filter,
                limit=payload.limit,
                retry_failed=payload.retry_failed,
                cooldown_seconds=payload.cooldown_seconds,
                db_manager=self.db_manager,
            )
        )

    def cancel_job(self, job_id: str) -> Dict[str, Any]:
        try:
            return sanitize_for_json(self.job_manager.cancel_job(job_id))
        except KeyError as exc:
            raise ResourceNotFoundError(str(exc)) from exc
