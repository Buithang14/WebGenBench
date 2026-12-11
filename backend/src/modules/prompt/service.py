"""Business service and disk helpers for Benchmark Tasks / Prompts."""

import io
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from PIL import Image
from sqlalchemy.orm import Session

from common.config.paths import REPO_ROOT, TASKS_DIR
from common.database import DatabaseSessionManager
from common.exceptions import DomainValidationError, ResourceConflictError, ResourceNotFoundError
from common.logging import logger
from common.schemas import to_asset_url
from modules.prompt.repository import TaskRepository
from modules.prompt.schemas import CreateTaskRequest, TaskData, TaskMeta, TaskSummary

DEFAULT_EXPECTED_FILES = ["index.html", "style.css", "script.js"]
DEFAULT_UI_REQUIREMENTS = ["Giao diện căn giữa màn hình.", "Responsive trên 3 viewports."]
DEFAULT_TECH_REQUIREMENTS = ["Sử dụng HTML5 ngữ nghĩa.", "CSS thuần và JS thuần."]


def find_task_directory(task_id: str, tasks_dir: Optional[Path] = None) -> Path:
    """Tìm thư mục của task dựa vào task_id (ví dụ: 'T01' -> 'tasks/T01_login')."""
    tasks_root = tasks_dir or TASKS_DIR
    if not tasks_root.is_dir():
        raise FileNotFoundError(f"Thư mục tasks không tồn tại: {tasks_root}")

    matched_dirs = [
        d for d in tasks_root.iterdir()
        if d.is_dir() and (d.name == task_id or d.name.startswith(f"{task_id}_"))
    ]
    if not matched_dirs:
        raise FileNotFoundError(f"Không tìm thấy thư mục nào cho Task ID '{task_id}' trong {tasks_root}")
    return matched_dirs[0]


def load_task(task_id: str, base_dir: Optional[Path] = None) -> TaskData:
    """Đọc, xác thực và nạp dữ liệu hoàn chỉnh cho một bài tập benchmark."""
    root = Path(base_dir) if base_dir else REPO_ROOT
    task_dir = find_task_directory(task_id, root / "tasks")
    meta_file = task_dir / "task_meta.yaml"

    if not meta_file.exists():
        raise FileNotFoundError(f"Không tìm thấy file task_meta.yaml tại: {meta_file}")

    with open(meta_file, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    meta = TaskMeta.model_validate(data)

    prompt_path = root / meta.prompt_file
    if not prompt_path.exists():
        fallback_prompt = task_dir / Path(meta.prompt_file).name
        if fallback_prompt.exists():
            prompt_path = fallback_prompt
        else:
            raise FileNotFoundError(f"Không tìm thấy file prompt tại: {prompt_path}")

    prompt_text = prompt_path.read_text(encoding="utf-8").strip()

    ref_image_path = root / meta.reference_image
    if not ref_image_path.exists():
        fallback_image = root / "designs" / Path(meta.reference_image).name
        if fallback_image.exists():
            ref_image_path = fallback_image
        else:
            raise FileNotFoundError(f"Không tìm thấy ảnh thiết kế mẫu tại: {ref_image_path}")

    try:
        with Image.open(ref_image_path) as img:
            dimensions = img.size
    except Exception as exc:
        raise ValueError(f"File ảnh tham chiếu không hợp lệ ({ref_image_path}): {exc}") from exc

    return TaskData(
        meta=meta,
        prompt_text=prompt_text,
        prompt_path=prompt_path,
        reference_image_path=ref_image_path,
        image_dimensions=dimensions,
    )


def list_available_tasks(tasks_dir: Optional[Path] = None) -> List[str]:
    """Liệt kê danh sách tất cả các task_id có sẵn trong thư mục tasks."""
    tasks_root = tasks_dir or TASKS_DIR
    if not tasks_root.is_dir():
        return []

    available: List[str] = []
    for entry in tasks_root.iterdir():
        meta_path = entry / "task_meta.yaml"
        if entry.is_dir() and meta_path.exists():
            try:
                with open(meta_path, "r", encoding="utf-8") as f:
                    meta_raw = yaml.safe_load(f)
                if meta_raw and "task_id" in meta_raw:
                    available.append(str(meta_raw["task_id"]))
            except Exception:
                continue
    return sorted(available)


def _validate_task_id(task_id: str) -> str:
    cleaned = task_id.strip()
    if not cleaned or not re.fullmatch(r"[A-Za-z0-9_-]{2,32}", cleaned):
        raise ValueError("Mã bài tập (task_id) chỉ được chứa chữ cái, số, '_' hoặc '-' (2–32 ký tự).")
    return cleaned


class PromptService:
    """Điều phối nghiệp vụ Task / Prompt giữa ổ đĩa (tasks/, designs/) và SQLite."""

    def __init__(self, db_manager: DatabaseSessionManager, base_dir: Optional[Path] = None):
        self.db_manager = db_manager
        self.repo = TaskRepository(db_manager)
        self.base_dir = Path(base_dir) if base_dir else REPO_ROOT

    def sync_task_from_disk(self, task_id: str, session: Optional[Session] = None) -> Dict[str, Any]:
        task_data = load_task(task_id, base_dir=self.base_dir)
        return self.repo.upsert_from_task_data(task_data, session=session)

    def sync_all_tasks_from_disk(self) -> int:
        available = list_available_tasks(self.base_dir / "tasks")
        count = 0
        with self.db_manager.get_session() as session:
            for tid in available:
                try:
                    self.sync_task_from_disk(tid, session=session)
                    count += 1
                except Exception as exc:
                    logger.warning(f"Lỗi khi sync bài tập '{tid}' vào SQLite: {exc}")
        logger.info(f"Đã đồng bộ {count}/{len(available)} bài tập vào bảng tasks trong SQLite.")
        return count

    def serialize_task(self, task_id: str) -> TaskSummary:
        task_data = load_task(task_id, base_dir=self.base_dir)
        ref_path = task_data.reference_image_path
        ref_size_kb = round(ref_path.stat().st_size / 1024.0, 1) if ref_path.exists() else None
        db_task = self.repo.get_by_id(task_id)
        return TaskSummary(
            task_id=task_data.meta.task_id,
            name=task_data.meta.name,
            title_vi=task_data.meta.title_vi,
            prompt_file=task_data.meta.prompt_file,
            prompt_text=task_data.prompt_text,
            reference_image=task_data.meta.reference_image,
            reference_image_url=to_asset_url(task_data.meta.reference_image, base_dir=self.base_dir),
            reference_image_exists=ref_path.exists(),
            reference_image_size_kb=ref_size_kb,
            image_dimensions=list(task_data.image_dimensions) if task_data.image_dimensions else None,
            expected_files=task_data.meta.expected_files,
            ui_requirements=task_data.meta.ui_requirements,
            technical_requirements=task_data.meta.technical_requirements,
            runs_count=db_task["runs_count"] if db_task else 0,
        )

    def list_tasks(self) -> List[TaskSummary]:
        items: List[TaskSummary] = []
        for tid in list_available_tasks(self.base_dir / "tasks"):
            try:
                items.append(self.serialize_task(tid))
            except Exception as exc:
                logger.warning(f"Bỏ qua task '{tid}' khi serialize: {exc}")
        return items

    def get_task_detail(self, task_id: str) -> TaskSummary:
        try:
            return self.serialize_task(task_id)
        except FileNotFoundError as exc:
            raise ResourceNotFoundError(str(exc)) from exc
        except ValueError as exc:
            raise DomainValidationError(str(exc)) from exc

    def create_task(self, payload: CreateTaskRequest) -> TaskSummary:
        try:
            tid = _validate_task_id(payload.task_id)
        except ValueError as exc:
            raise DomainValidationError(str(exc)) from exc

        clean_name = payload.name.strip()
        clean_title = payload.title_vi.strip()
        if not clean_name or not clean_title:
            raise DomainValidationError("Tên bài tập và tiêu đề tiếng Việt không được để trống.")

        existing = list_available_tasks(self.base_dir / "tasks")
        if tid in existing:
            raise ResourceConflictError(f"Bài tập '{tid}' đã tồn tại.")

        safe_slug = (
            re.sub(r"[^a-z0-9_]+", "_", clean_name.lower().replace("-", "_").replace(" ", "_")).strip("_")
            or "task"
        )
        new_task_dir = self.base_dir / "tasks" / f"{tid}_{safe_slug}"
        new_task_dir.mkdir(parents=True, exist_ok=True)

        prompt_file = new_task_dir / "prompt.txt"
        prompt_val = payload.prompt_text.strip() or f"Tạo giao diện {clean_title}"
        prompt_file.write_text(prompt_val, encoding="utf-8")

        ref_rel = f"designs/{tid}_reference.png"
        ref_abs = self.base_dir / ref_rel
        if not ref_abs.exists():
            ref_abs.parent.mkdir(parents=True, exist_ok=True)
            placeholder = Image.new("RGB", (1440, 900), color="#F8FAFC")
            placeholder.save(ref_abs, format="PNG")

        meta_content = {
            "task_id": tid,
            "name": clean_name,
            "title_vi": clean_title,
            "prompt_file": f"tasks/{new_task_dir.name}/prompt.txt",
            "reference_image": ref_rel,
            "expected_files": payload.expected_files or list(DEFAULT_EXPECTED_FILES),
            "ui_requirements": (
                payload.ui_requirements if payload.ui_requirements is not None else list(DEFAULT_UI_REQUIREMENTS)
            ),
            "technical_requirements": (
                payload.technical_requirements
                if payload.technical_requirements is not None
                else list(DEFAULT_TECH_REQUIREMENTS)
            ),
        }
        meta_file = new_task_dir / "task_meta.yaml"
        with open(meta_file, "w", encoding="utf-8") as f:
            yaml.dump(meta_content, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

        self.sync_task_from_disk(tid)
        return self.serialize_task(tid)

    def update_prompt(self, task_id: str, prompt_text: str) -> TaskSummary:
        try:
            task_data = load_task(task_id, base_dir=self.base_dir)
        except FileNotFoundError as exc:
            raise ResourceNotFoundError(str(exc)) from exc

        clean_prompt = prompt_text.strip()
        if not clean_prompt:
            raise DomainValidationError("Nội dung Prompt không được để trống.")

        task_data.prompt_path.write_text(clean_prompt, encoding="utf-8")
        self.sync_task_from_disk(task_id)
        return self.serialize_task(task_id)

    def update_requirements(
        self,
        task_id: str,
        ui_requirements: List[str],
        technical_requirements: List[str],
    ) -> TaskSummary:
        try:
            task_dir = find_task_directory(task_id, self.base_dir / "tasks")
        except FileNotFoundError as exc:
            raise ResourceNotFoundError(str(exc)) from exc

        meta_file_path = task_dir / "task_meta.yaml"
        with open(meta_file_path, "r", encoding="utf-8") as f:
            curr_meta = yaml.safe_load(f) or {}

        curr_meta["ui_requirements"] = [line.strip() for line in ui_requirements if line and line.strip()]
        curr_meta["technical_requirements"] = [
            line.strip() for line in technical_requirements if line and line.strip()
        ]

        with open(meta_file_path, "w", encoding="utf-8") as f:
            yaml.dump(curr_meta, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

        self.sync_task_from_disk(task_id)
        return self.serialize_task(task_id)

    def upload_reference_image(
        self,
        task_id: str,
        content_type: Optional[str],
        image_bytes: bytes,
    ) -> TaskSummary:
        if content_type and not content_type.startswith("image/"):
            raise DomainValidationError("Chỉ chấp nhận tệp hình ảnh (PNG, JPG, JPEG).")
        if not image_bytes:
            raise DomainValidationError("Tệp ảnh tải lên bị rỗng.")

        try:
            task_dir = find_task_directory(task_id, self.base_dir / "tasks")
            task_data = load_task(task_id, base_dir=self.base_dir)
        except FileNotFoundError as exc:
            raise ResourceNotFoundError(str(exc)) from exc

        try:
            with Image.open(io.BytesIO(image_bytes)) as img:
                rgb_img = img.convert("RGBA") if img.mode in ("RGBA", "LA", "P") else img.convert("RGB")
                target_design_path = self.base_dir / task_data.meta.reference_image
                target_design_path.parent.mkdir(parents=True, exist_ok=True)
                rgb_img.save(target_design_path, format="PNG")

                local_task_ref = task_dir / "reference.png"
                rgb_img.save(local_task_ref, format="PNG")
        except Exception as exc:
            raise DomainValidationError(f"Lỗi xử lý ảnh tải lên: {exc}") from exc

        self.sync_task_from_disk(task_id)
        return self.serialize_task(task_id)
