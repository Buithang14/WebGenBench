"""experiment/batch_runner.py
Module quản lý ma trận thí nghiệm hàng loạt (Batch Experiment Runner)
Hỗ trợ điều phối lô 144 lượt chạy theo từng IDE, tự động Render + Chấm 6 tiêu chí,
cơ chế Resume, Retry Failed, bắt lỗi độc lập từng lượt và nghỉ Cooldown từ config/settings.yaml.
"""

import datetime
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from PIL import Image, ImageGrab

from config.loader import SettingsConfig, load_settings, load_tools
from config.logger import logger
from experiment.single_runner import create_ide_adapter, execute_single_run
from experiment.task_loader import list_available_tasks
from metrics.evaluator import evaluate_run
from storage.db_manager import DBManager
from storage.models import Experiment, Run

BASE_DIR = Path(__file__).resolve().parent.parent


class BatchRunner:
    """Lớp tương thích ngược quản lý ma trận kế hoạch thí nghiệm dạng danh sách."""

    def __init__(self, repetitions: int = 3, db_manager: Optional[DBManager] = None):
        self.repetitions = repetitions
        self.db = db_manager or DBManager()

    def generate_full_matrix(
        self,
        ides: Optional[List[str]] = None,
        tasks: Optional[List[str]] = None,
        conditions: Optional[List[str]] = None,
        repetitions: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Sinh toàn bộ ma trận thí nghiệm dự kiến: IDEs × Tasks × Conditions × Repetitions."""
        tools_cfg = load_tools()
        target_ides = ides or list(tools_cfg.tools.keys())
        target_tasks = tasks or list_available_tasks()
        target_conditions = conditions or ["text_only", "text_image"]
        n_reps = repetitions or self.repetitions

        matrix: List[Dict[str, Any]] = []
        for ide in target_ides:
            for task_id in target_tasks:
                for cond in target_conditions:
                    for rep in range(1, n_reps + 1):
                        run_id = f"{ide}_{task_id}_{cond}_rep{rep}"
                        matrix.append({
                            "run_id": run_id,
                            "ide_name": ide,
                            "task_id": task_id,
                            "prompt_condition": cond,
                            "repetition": rep,
                        })
        return matrix

    def get_matrix_progress(self, matrix: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Đối chiếu ma trận với CSDL SQLite để thống kê số run đã hoàn thành, lỗi và chưa chạy."""
        if matrix is None:
            matrix = self.generate_full_matrix()

        with self.db.get_session() as session:
            existing_runs = session.query(Run).all()
            run_map = {r.id: r for r in existing_runs}

        completed: List[Dict[str, Any]] = []
        failed: List[Dict[str, Any]] = []
        pending: List[Dict[str, Any]] = []

        for item in matrix:
            r_id = item["run_id"]
            db_run = run_map.get(r_id)
            if db_run:
                item_with_status = {**item, "status": db_run.status, "duration": db_run.duration_seconds}
                if db_run.status == "SUCCESS":
                    completed.append(item_with_status)
                else:
                    failed.append(item_with_status)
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
    """Bộ điều phối thực nghiệm hàng loạt quy mô 144 lượt chạy dựa trên CSDL SQLite.

    Đặc điểm kiến trúc:
    - Nhóm và chạy tuần tự theo từng IDE (cursor -> windsurf -> vscode) để tránh bật/tắt IDE xen kẽ.
    - Hỗ trợ lọc theo IDE, Task, giới hạn số lượt (--limit), tiếp tục chạy (--resume) và chạy lại lỗi (--retry-failed).
    - Tự động kết xuất Playwright + chấm điểm 6 tiêu chí ngay sau mỗi lượt sinh code thành công.
    - Bắt mọi ngoại lệ ở cấp từng lượt chạy, chụp ảnh lỗi, đóng tiến trình treo và tiếp tục lô.
    - Dừng an toàn khi nhấn Ctrl+C mà không làm mất tiến độ.
    """

    _CONDITION_ORDER = {"text_only": 0, "text_image": 1}

    def __init__(
        self,
        experiment_id: str = "exp_main_144",
        db_manager: Optional[DBManager] = None,
        settings: Optional[SettingsConfig] = None,
        run_executor: Optional[Callable[..., Dict[str, Any]]] = None,
        evaluator_fn: Optional[Callable[..., Dict[str, Any]]] = None,
    ):
        self.experiment_id = experiment_id
        self.db = db_manager or DBManager()
        self.settings = settings or load_settings()
        self.tools_cfg = load_tools()
        self._run_executor = run_executor
        self._evaluator_fn = evaluator_fn

    def _ide_sort_key(self, ide_name: str) -> int:
        ide_order = list(self.tools_cfg.tools.keys())
        low = (ide_name or "").lower()
        return ide_order.index(low) if low in ide_order else len(ide_order)

    def _get_experiment_or_raise(self, session) -> Experiment:
        exp = session.query(Experiment).filter(Experiment.name == self.experiment_id).first()
        if not exp:
            raise KeyError(
                f"Không tìm thấy chiến dịch '{self.experiment_id}' trong CSDL SQLite. "
                f"Hãy chạy lệnh 'python main.py generate-matrix --experiment-id {self.experiment_id}' trước."
            )
        return exp

    @staticmethod
    def list_experiments(db_manager: Optional[DBManager] = None) -> List[Dict[str, Any]]:
        """Liệt kê toàn bộ các chiến dịch (experiments) hiện có trong SQLite."""
        db = db_manager or DBManager()
        db.init_db(auto_sync_tasks=False)
        items: List[Dict[str, Any]] = []
        with db.get_session() as session:
            exps = session.query(Experiment).order_by(Experiment.created_at.desc()).all()
            for exp in exps:
                total = len(exp.runs)
                success_cnt = sum(1 for r in exp.runs if r.status == "SUCCESS")
                pending_cnt = sum(1 for r in exp.runs if r.status == "PENDING")
                failed_cnt = sum(1 for r in exp.runs if r.status in ("FAILED", "TIMEOUT", "ERROR"))
                items.append({
                    "id": exp.id,
                    "experiment_id": exp.name,
                    "description": exp.description,
                    "status": exp.status,
                    "total_runs": total,
                    "success_count": success_cnt,
                    "pending_count": pending_cnt,
                    "failed_count": failed_cnt,
                    "completion_percent": round(success_cnt / total * 100, 1) if total > 0 else 0.0,
                    "created_at": exp.created_at.isoformat() if exp.created_at else None,
                })
        return items

    def get_status_summary(
        self,
        ide_filter: Optional[str] = None,
        task_filter: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Thống kê chi tiết tiến độ chiến dịch theo trạng thái và từng IDE."""
        self.db.init_db(auto_sync_tasks=False)
        with self.db.get_session() as session:
            exp = self._get_experiment_or_raise(session)
            query = session.query(Run).filter(Run.experiment_id == exp.id)
            if ide_filter:
                query = query.filter(Run.ide_name == ide_filter.lower())
            if task_filter:
                query = query.filter(Run.task_id == task_filter.upper())

            runs: List[Run] = query.all()
            runs.sort(
                key=lambda r: (
                    self._ide_sort_key(r.ide_name),
                    r.task_id,
                    r.repetition_num or 1,
                    self._CONDITION_ORDER.get(r.prompt_condition, 99),
                )
            )

            counts = {
                "PENDING": 0,
                "RUNNING": 0,
                "SUCCESS": 0,
                "TIMEOUT": 0,
                "FAILED": 0,
            }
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

                run_rows.append({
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
                })

            for ide_key, stats in by_ide.items():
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
        """Lấy danh sách các lượt cần chạy, gom nhóm tối ưu theo từng IDE (cursor -> windsurf -> vscode)."""
        self.db.init_db(auto_sync_tasks=False)
        allowed_statuses = {"PENDING"}
        if retry_failed:
            allowed_statuses.update({"FAILED", "TIMEOUT", "ERROR"})

        with self.db.get_session() as session:
            exp = self._get_experiment_or_raise(session)
            query = session.query(Run).filter(Run.experiment_id == exp.id)
            if ide_filter:
                query = query.filter(Run.ide_name == ide_filter.lower())
            if task_filter:
                query = query.filter(Run.task_id == task_filter.upper())

            matched = [r for r in query.all() if r.status in allowed_statuses]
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

    def _update_run_state(
        self,
        run_id: str,
        status: str,
        error_message: Optional[str] = None,
        duration_seconds: Optional[float] = None,
        start_time: Optional[str] = None,
    ) -> None:
        with self.db.get_session() as session:
            run_obj = session.query(Run).filter(Run.id == run_id).first()
            if run_obj:
                run_obj.status = status
                run_obj.error_message = error_message
                if duration_seconds is not None:
                    run_obj.duration_seconds = float(duration_seconds)
                if start_time is not None:
                    run_obj.start_time = start_time

    def _update_experiment_status(self, forced_status: Optional[str] = None) -> None:
        with self.db.get_session() as session:
            exp = session.query(Experiment).filter(Experiment.name == self.experiment_id).first()
            if not exp:
                return
            if forced_status:
                exp.status = forced_status
                return
            runs = session.query(Run).filter(Run.experiment_id == exp.id).all()
            if runs and all(r.status == "SUCCESS" for r in runs):
                exp.status = "COMPLETED"
            elif any(r.status == "RUNNING" for r in runs):
                exp.status = "RUNNING"
            elif any(r.status == "SUCCESS" for r in runs):
                exp.status = "IN_PROGRESS"
            else:
                exp.status = "PENDING"

    @staticmethod
    def _capture_error_screenshot(run_id: str) -> Optional[Path]:
        """Chụp ảnh màn hình lỗi lưu vào logs/ để phục vụ chẩn đoán khi có exception."""
        log_dir = BASE_DIR / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        out_path = log_dir / f"batch_error_{run_id}.png"
        try:
            shot = ImageGrab.grab()
            shot.save(str(out_path))
            logger.info(f"Đã chụp ảnh màn hình lỗi lưu tại: {out_path}")
            return out_path
        except Exception:
            try:
                placeholder = Image.new("RGB", (640, 360), color="#1E1E1E")
                placeholder.save(str(out_path))
                return out_path
            except Exception:
                return None

    @staticmethod
    def _cleanup_lingering_ide(ide_name: str) -> None:
        """Cố gắng đóng cửa sổ IDE còn treo sau khi xảy ra lỗi ngoại lệ."""
        try:
            adapter = create_ide_adapter(ide_name)
            if adapter.connect_window(timeout=2):
                adapter.close_ide()
                logger.info(f"Đã dọn dẹp cửa sổ {ide_name.upper()} còn treo sau lỗi.")
        except Exception:
            pass

    @staticmethod
    def _sleep_cooldown(seconds: int) -> None:
        """Nghỉ cooldown theo từng nhịp 1 giây để vẫn đáp ứng Ctrl+C tức thì."""
        if seconds <= 0:
            return
        logger.info(f"Nghỉ cooldown {seconds}s giữa các lượt chạy để giải phóng RAM/CPU...")
        remaining = float(seconds)
        while remaining > 0:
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
    ) -> Dict[str, Any]:
        """Thực thi vòng lặp hàng loạt khép kín cho chiến dịch `self.experiment_id`."""
        effective_cooldown = (
            cooldown_seconds
            if cooldown_seconds is not None
            else self.settings.timing.cooldown_seconds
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
            logger.info(
                f"Không có lượt chạy nào ở trạng thái chờ cho chiến dịch '{self.experiment_id}' "
                f"(ide={ide_filter}, task={task_filter}, retry_failed={retry_failed})."
            )
            self._update_experiment_status()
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
        self._update_experiment_status(forced_status="RUNNING")

        executor_fn = self._run_executor or execute_single_run
        eval_fn = self._evaluator_fn or evaluate_run

        succeeded = 0
        failed = 0
        timeout_cnt = 0
        interrupted = False
        results: List[Dict[str, Any]] = []
        current_run_id: Optional[str] = None
        current_ide: Optional[str] = None

        try:
            for idx, item in enumerate(queue, 1):
                run_id = item["run_id"]
                ide_name = item["ide_name"]
                task_id = item["task_id"]
                condition = item["prompt_condition"]
                blind_code = item["blind_code"]
                current_run_id = run_id
                current_ide = ide_name

                logger.info(
                    f"--- [{idx}/{len(queue)}] Đang thực thi {run_id} "
                    f"(IDE={ide_name.upper()} | Task={task_id} | Cond={condition} | Blind={blind_code}) ---"
                )

                # 1. Cập nhật trạng thái sang RUNNING trong SQLite
                start_iso = datetime.datetime.now().isoformat()
                run_start_ts = time.time()
                self._update_run_state(
                    run_id=run_id,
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
                    # 2. Chạy IDE thật sinh code + thu thập artifact
                    exec_res = executor_fn(
                        ide_name=ide_name,
                        task_id=task_id,
                        condition=condition,
                        run_id=run_id,
                        timeout_seconds=effective_timeout,
                        quiet_period_seconds=effective_quiet,
                    )
                    exec_status = (exec_res or {}).get("status", "FAILED")
                    exec_duration = float(
                        (exec_res or {}).get("duration_seconds", round(time.time() - run_start_ts, 2))
                    )
                    exec_error = (exec_res or {}).get("error_message")

                    if exec_status == "SUCCESS":
                        # 3. Tự động chấm điểm (Playwright render 3 màn hình + 6 tiêu chí + đồng bộ SQLite)
                        logger.info(f"[{run_id}] Sinh code thành công ({exec_duration:.2f}s). Bắt đầu chấm điểm tự động...")
                        eval_report = eval_fn(run_id=run_id, task_id=task_id)
                        total_score = (eval_report or {}).get("total_score")

                        self._update_run_state(
                            run_id=run_id,
                            status="SUCCESS",
                            error_message=None,
                            duration_seconds=exec_duration,
                            start_time=start_iso,
                        )
                        succeeded += 1
                        run_outcome["status"] = "SUCCESS"
                        run_outcome["duration_seconds"] = round(exec_duration, 2)
                        run_outcome["total_score"] = total_score
                        logger.success(
                            f"[{idx}/{len(queue)}] Hoàn tất {run_id} -> SUCCESS | Điểm: {total_score}"
                        )
                    elif exec_status == "TIMEOUT":
                        self._update_run_state(
                            run_id=run_id,
                            status="TIMEOUT",
                            error_message=exec_error or f"Timeout {effective_timeout}s exceeded.",
                            duration_seconds=exec_duration,
                            start_time=start_iso,
                        )
                        timeout_cnt += 1
                        run_outcome["status"] = "TIMEOUT"
                        run_outcome["duration_seconds"] = round(exec_duration, 2)
                        run_outcome["error_message"] = exec_error
                        logger.error(f"[{idx}/{len(queue)}] {run_id} kết thúc với TIMEOUT: {exec_error}")
                    else:
                        self._update_run_state(
                            run_id=run_id,
                            status="FAILED",
                            error_message=exec_error or f"Run ended with status={exec_status}",
                            duration_seconds=exec_duration,
                            start_time=start_iso,
                        )
                        failed += 1
                        run_outcome["status"] = "FAILED"
                        run_outcome["duration_seconds"] = round(exec_duration, 2)
                        run_outcome["error_message"] = exec_error
                        logger.error(f"[{idx}/{len(queue)}] {run_id} thất bại ({exec_status}): {exec_error}")

                except KeyboardInterrupt:
                    raise
                except Exception as e:
                    elapsed = round(time.time() - run_start_ts, 2)
                    logger.error(f"[{idx}/{len(queue)}] Ngoại lệ không mong muốn ở {run_id}: {e}")
                    if self._run_executor is None:
                        self._capture_error_screenshot(run_id)
                        self._cleanup_lingering_ide(ide_name)

                    self._update_run_state(
                        run_id=run_id,
                        status="FAILED",
                        error_message=str(e),
                        duration_seconds=elapsed,
                        start_time=start_iso,
                    )
                    failed += 1
                    run_outcome["status"] = "FAILED"
                    run_outcome["duration_seconds"] = elapsed
                    run_outcome["error_message"] = str(e)

                results.append(run_outcome)
                current_run_id = None
                current_ide = None

                if progress_callback is not None:
                    try:
                        progress_callback(idx, len(queue), run_outcome)
                    except Exception:
                        pass

                # 4. Nghỉ cooldown giữa các lượt chạy (không nghỉ sau lượt cuối cùng)
                if idx < len(queue):
                    self._sleep_cooldown(effective_cooldown)

        except KeyboardInterrupt:
            interrupted = True
            logger.warning("Nhận tín hiệu dừng an toàn (Ctrl+C)! Đang lưu tiến độ hiện tại...")
            if current_run_id is not None:
                # Khôi phục lượt đang dở về PENDING để lần sau --resume chạy tiếp chính xác
                self._update_run_state(
                    run_id=current_run_id,
                    status="PENDING",
                    error_message="Interrupted by user (Ctrl+C) - ready to resume",
                )
            if current_ide is not None and self._run_executor is None:
                self._cleanup_lingering_ide(current_ide)
            self._update_experiment_status(forced_status="PAUSED")
        else:
            self._update_experiment_status()

        summary = {
            "experiment_id": self.experiment_id,
            "planned_in_batch": len(queue),
            "processed": len(results),
            "succeeded": succeeded,
            "failed": failed,
            "timeout": timeout_cnt,
            "interrupted": interrupted,
            "results": results,
        }
        logger.info(
            f"========== KẾT THÚC BATCH RUN: [{self.experiment_id}] | "
            f"Xử lý: {summary['processed']}/{summary['planned_in_batch']} | "
            f"SUCCESS={succeeded}, TIMEOUT={timeout_cnt}, FAILED={failed}, INTERRUPTED={interrupted} =========="
        )
        return summary
