"""Pure filesystem artifact collector (code copy, SHA-256 integrity hash, LOC count)."""

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

from common.config.paths import OUTPUTS_DIR
from common.logging import logger


class ArtifactCollector:
    """Bộ thu thập và lưu trữ toàn vẹn project kết quả sinh ra bởi IDE AI Agent."""

    def __init__(self, base_output_dir: Optional[Path] = None):
        self.base_output_dir = Path(base_output_dir) if base_output_dir else OUTPUTS_DIR

    @staticmethod
    def calculate_file_sha256(file_path: Path) -> str:
        hasher = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(65536):
                hasher.update(chunk)
        return hasher.hexdigest()

    @staticmethod
    def calculate_project_sha256(project_dir: Path) -> str:
        hasher = hashlib.sha256()
        all_files = sorted([p for p in project_dir.rglob("*") if p.is_file()])
        for p in all_files:
            rel_path = p.relative_to(project_dir).as_posix()
            hasher.update(rel_path.encode("utf-8"))
            with open(p, "rb") as f:
                while chunk := f.read(65536):
                    hasher.update(chunk)
        return hasher.hexdigest()

    @staticmethod
    def count_lines_of_code(file_path: Path) -> int:
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return sum(1 for _ in f)
        except Exception:
            return 0

    def collect_run_artifacts(
        self,
        run_id: str,
        workspace_dir: Path,
        metadata: Dict[str, Any],
    ) -> Path:
        workspace_dir = Path(workspace_dir).resolve()
        run_dir = (self.base_output_dir / run_id).resolve()
        project_dest_dir = run_dir / "project"

        if project_dest_dir.exists():
            shutil.rmtree(project_dest_dir)
        project_dest_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"Đang thu thập kết quả từ '{workspace_dir}' vào '{project_dest_dir}'...")

        copied_files: List[str] = []
        if workspace_dir.exists():
            for item in workspace_dir.iterdir():
                if item.name == ".gitkeep":
                    continue
                dest = project_dest_dir / item.name
                if item.is_file():
                    shutil.copy2(item, dest)
                    copied_files.append(item.name)
                elif item.is_dir():
                    shutil.copytree(item, dest)
                    for sub in dest.rglob("*"):
                        if sub.is_file():
                            copied_files.append(sub.relative_to(project_dest_dir).as_posix())

        copied_files.sort()

        entry_html: Optional[str] = None
        if (project_dest_dir / "index.html").exists():
            entry_html = "index.html"
        else:
            for f_name in copied_files:
                if f_name.lower().endswith(".html"):
                    entry_html = f_name
                    break

        total_loc = 0
        code_extensions = {".html", ".htm", ".css", ".js", ".ts", ".json"}
        for f_name in copied_files:
            p = project_dest_dir / f_name
            if p.suffix.lower() in code_extensions:
                total_loc += self.count_lines_of_code(p)

        sha256_hash = self.calculate_project_sha256(project_dest_dir) if copied_files else ""

        run_meta = {
            "run_id": run_id,
            "ide": metadata.get("ide", "unknown"),
            "agent": metadata.get("agent", "unknown"),
            "model": metadata.get("model", "unknown"),
            "task_id": metadata.get("task_id", "unknown"),
            "condition": metadata.get("condition", "text_only"),
            "start_time": metadata.get("start_time"),
            "duration_seconds": metadata.get("duration_seconds", 0.0),
            "status": metadata.get("status", "UNKNOWN"),
            "files": copied_files,
            "entry_html": entry_html,
            "total_loc": total_loc,
            "sha256_hash": sha256_hash,
            "error_message": metadata.get("error_message"),
        }
        for k, v in metadata.items():
            if k not in run_meta:
                run_meta[k] = v

        metadata_file = run_dir / "run_metadata.json"
        with open(metadata_file, "w", encoding="utf-8") as f:
            json.dump(run_meta, f, indent=2, ensure_ascii=False)

        logger.success(
            f"Đã thu thập thành công {len(copied_files)} tệp vào: {project_dest_dir} "
            f"(Entry: {entry_html}, LOC: {total_loc}, SHA256: {sha256_hash[:10]}...)"
        )
        return run_dir
