"""experiment/matrix_generator.py
Bộ sinh ma trận thực nghiệm chuẩn (3 IDEs x 8 Tasks x 2 Conditions x 3 Repetitions = 144 lượt chạy)
kèm gán mã ẩn danh (Blind Codes) và lưu vào CSDL SQLite một cách idempotent.
"""

import json
from typing import Any, Dict, List, Optional

from config.loader import load_all_configs
from config.logger import logger
from experiment.task_loader import list_available_tasks, load_task
from qualitative.blind_mapper import assign_blind_codes
from storage.db_manager import DBManager
from storage.models import Experiment, Run


DEFAULT_CONDITIONS = ["text_only", "text_image"]


def generate_experiment_matrix(
    experiment_id: str = "exp_main_144",
    repetitions: int = 3,
    seed: int = 42,
    overwrite: bool = False,
    db_manager: Optional[DBManager] = None,
    ides: Optional[List[str]] = None,
    tasks: Optional[List[str]] = None,
    conditions: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Sinh ma trận thực nghiệm đầy đủ (mặc định 3x8x2x3 = 144 lượt chạy) vào SQLite.

    - Đọc cấu hình IDE từ config/tools.yaml, danh sách Task từ tasks/ và tham số từ config/settings.yaml.
    - Tạo bản ghi chiến dịch trong bảng `experiments` với snapshot cấu hình đầy đủ.
    - Tạo các bản ghi trong bảng `runs` với `status='PENDING'` và `blind_code` ngẫu nhiên (Sample #001 -> Sample #144).
    - Đảm bảo tính idempotent khi overwrite=False và tuyệt đối không xóa/ghi đè các lượt chạy độc lập khác (như run_001).
    """
    if repetitions <= 0:
        raise ValueError("Số lần lặp (repetitions) phải lớn hơn 0.")

    app_cfg = load_all_configs()
    tools_map = app_cfg.tools.tools

    target_ides = [i.lower() for i in (ides or list(tools_map.keys()))]
    target_tasks = list(tasks) if tasks is not None else list_available_tasks()
    target_conditions = list(conditions) if conditions is not None else list(DEFAULT_CONDITIONS)

    if not target_ides:
        raise ValueError("Danh sách IDE không được rỗng.")
    if not target_tasks:
        raise ValueError("Danh sách bài tập (tasks) không được rỗng.")

    # Nạp trước prompt của từng task
    task_prompts: Dict[str, str] = {}
    for tid in target_tasks:
        try:
            task_prompts[tid] = load_task(tid).prompt_text
        except Exception as e:
            logger.warning(f"Không thể đọc prompt của task '{tid}': {e}")
            task_prompts[tid] = ""

    # 1. Sinh danh sách tổ hợp theo thứ tự chuẩn: IDE -> Task -> Repetition -> Condition
    planned_records: List[Dict[str, Any]] = []
    for ide in target_ides:
        tool_info = tools_map.get(ide)
        agent_name = tool_info.agent_name if tool_info else f"{ide}_agent"
        model_name = tool_info.fixed_model if tool_info else "auto"
        ide_version = getattr(tool_info, "ide_version", None) if tool_info else None

        for tid in target_tasks:
            for rep in range(1, repetitions + 1):
                for cond in target_conditions:
                    run_id = f"{experiment_id}__{ide}__{tid}__{cond}__r{rep}"
                    planned_records.append({
                        "run_id": run_id,
                        "ide_name": ide,
                        "agent_name": agent_name,
                        "model_name": model_name,
                        "ide_version": ide_version,
                        "task_id": tid,
                        "prompt_condition": cond,
                        "repetition_num": rep,
                        "prompt_used": task_prompts.get(tid, ""),
                        "status": "PENDING",
                    })

    # 2. Gán mã ẩn danh xáo trộn cố định bằng seed (Sample #001 -> Sample #144)
    assign_blind_codes(planned_records, seed=seed)

    total_planned = len(planned_records)

    # Snapshot cấu hình để lưu cùng bản ghi Experiment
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
        "tools": {
            k: v.model_dump() for k, v in tools_map.items() if k in target_ides
        },
    }

    db = db_manager or DBManager()
    db.init_db(auto_sync_tasks=True)

    created_count = 0
    skipped_existing_count = 0
    overwritten_count = 0

    with db.get_session() as session:
        exp_obj: Optional[Experiment] = (
            session.query(Experiment).filter(Experiment.name == experiment_id).first()
        )
        description = (
            f"Ma trận thực nghiệm {len(target_ides)} IDEs × {len(target_tasks)} Tasks × "
            f"{len(target_conditions)} Conditions × {repetitions} Reps = {total_planned} lượt chạy"
        )

        if not exp_obj:
            exp_obj = Experiment(
                name=experiment_id,
                description=description,
                config_snapshot_json=json.dumps(config_snapshot, ensure_ascii=False, indent=2),
                status="PENDING",
            )
            session.add(exp_obj)
            session.flush()
        else:
            exp_obj.description = description
            exp_obj.config_snapshot_json = json.dumps(config_snapshot, ensure_ascii=False, indent=2)
            if overwrite:
                exp_obj.status = "PENDING"
                # Chỉ xóa các run thuộc đúng chiến dịch này (không ảnh hưởng run_001 hay chiến dịch khác)
                existing_exp_runs = session.query(Run).filter(Run.experiment_id == exp_obj.id).all()
                overwritten_count = len(existing_exp_runs)
                for old_run in existing_exp_runs:
                    session.delete(old_run)
                session.flush()

        exp_db_id = exp_obj.id

        for rec in planned_records:
            existing_run = session.query(Run).filter(Run.id == rec["run_id"]).first()
            if existing_run is not None:
                # Đảm bảo liên kết đúng experiment_id nếu bị thiếu
                if existing_run.experiment_id is None:
                    existing_run.experiment_id = exp_db_id
                skipped_existing_count += 1
                continue

            new_run = Run(
                id=rec["run_id"],
                experiment_id=exp_db_id,
                ide_name=rec["ide_name"],
                agent_name=rec["agent_name"],
                model_name=rec["model_name"],
                ide_version=rec["ide_version"],
                task_id=rec["task_id"],
                prompt_condition=rec["prompt_condition"],
                repetition_num=rec["repetition_num"],
                prompt_used=rec["prompt_used"],
                duration_seconds=0.0,
                status="PENDING",
                blind_code=rec["blind_code"],
            )
            session.add(new_run)
            created_count += 1

        session.flush()

    breakdown_by_ide: Dict[str, int] = {}
    breakdown_by_condition: Dict[str, int] = {}
    breakdown_by_task: Dict[str, int] = {}
    for rec in planned_records:
        breakdown_by_ide[rec["ide_name"]] = breakdown_by_ide.get(rec["ide_name"], 0) + 1
        breakdown_by_condition[rec["prompt_condition"]] = breakdown_by_condition.get(rec["prompt_condition"], 0) + 1
        breakdown_by_task[rec["task_id"]] = breakdown_by_task.get(rec["task_id"], 0) + 1

    logger.success(
        f"Ma trận '{experiment_id}': tổng {total_planned} lượt "
        f"(tạo mới: {created_count}, giữ nguyên đã có: {skipped_existing_count}, ghi đè: {overwritten_count})."
    )

    return {
        "experiment_id": experiment_id,
        "experiment_db_id": exp_db_id,
        "total_planned": total_planned,
        "created_count": created_count,
        "skipped_existing_count": skipped_existing_count,
        "overwritten_count": overwritten_count,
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

