"""Overview, Scientific Analytics Tables (4 Tables + Master Dataset) & Export service."""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from common.config import CONFIGS_DIR, REPO_ROOT, load_scoring, load_tools
from common.database import DatabaseSessionManager
from common.exceptions import ResourceNotFoundError
from common.schemas import df_to_records, sanitize_for_json
from engines.evaluator.report_tables import (
    build_table1_ide_comparison,
    build_table2_condition_comparison,
    build_table3_task_breakdown,
    build_table4_human_ratings_from_records,
)
from modules.report.repository import ReportRepository
from modules.run.repository import RunRepository

CSV_TABLE_MAP = {
    "table1": ("table1_ide_comparison", "table1_ide_comparison"),
    "table2": ("table2_condition_comparison", "table2_condition_comparison"),
    "table3": ("table3_task_breakdown", "table3_task_breakdown"),
    "table4_ratings": ("table4_human_ratings", "table4_human_ratings"),
    "table4_irr": ("table4_inter_rater_agreement", "table4_inter_rater_agreement"),
    "master": ("master_dataset", "master_dataset"),
}


def _df_to_markdown(frame: pd.DataFrame) -> str:
    clean_df = frame.drop(columns=["ide_key"], errors="ignore")
    try:
        return clean_df.to_markdown(index=False)
    except Exception:
        return clean_df.to_string(index=False)


class ReportService:
    """Nghiệp vụ tổng hợp KPI, 4 bảng báo cáo khoa học và xuất CSV/JSON/Markdown."""

    def __init__(
        self,
        db_manager: DatabaseSessionManager,
        base_dir: Optional[Path] = None,
        config_dir: Optional[Path] = None,
    ):
        self.db_manager = db_manager
        self.repo = ReportRepository(db_manager)
        self.base_dir = Path(base_dir) if base_dir else REPO_ROOT
        self.config_dir = Path(config_dir) if config_dir else CONFIGS_DIR

    def get_overview(self) -> Dict[str, Any]:
        all_runs, radar_series = self.repo.load_overview_runs()
        total_runs = len(all_runs)
        scores = [r["weighted_total_score"] for r in all_runs if r.get("weighted_total_score") is not None]
        avg_score = round(sum(scores) / len(scores), 2) if scores else 0.0
        successful_runs = sum(1 for r in all_runs if r.get("status") == "SUCCESS")
        success_rate = round((successful_runs / total_runs) * 100.0, 1) if total_runs > 0 else 0.0
        total_loc = sum(int(r.get("total_loc") or 0) for r in all_runs)

        tools_cfg = load_tools(config_dir=self.config_dir)
        scoring_cfg = load_scoring(config_dir=self.config_dir)

        return sanitize_for_json(
            {
                "kpis": {
                    "total_runs": total_runs,
                    "avg_score": avg_score,
                    "successful_runs": successful_runs,
                    "success_rate": success_rate,
                    "total_loc": total_loc,
                },
                "runs": all_runs,
                "radar_series": radar_series,
                "weights": scoring_cfg.weights.model_dump(),
                "tools": {k: v.model_dump() for k, v in tools_cfg.tools.items()},
            }
        )

    def list_analytics_experiments(self) -> List[str]:
        return self.repo.list_experiment_names()

    def generate_all_report_tables(self, experiment_id: Optional[str] = None) -> Dict[str, Any]:
        exp_param = None if (not experiment_id or experiment_id.upper() == "ALL") else experiment_id
        self.db_manager.create_all_tables()

        master_df = self.repo.load_master_dataset(experiment_id=exp_param, success_only=True)
        task_map = self.repo.load_task_name_map()
        rating_rows = self.repo.load_human_rating_rows(experiment_id=exp_param)

        table1 = build_table1_ide_comparison(master_df)
        table2 = build_table2_condition_comparison(master_df)
        table3 = build_table3_task_breakdown(master_df, task_map=task_map)
        table4_ratings, table4_agreement, agreement_dict = build_table4_human_ratings_from_records(rating_rows)

        return {
            "experiment_id": exp_param or "ALL",
            "success_run_count": int(len(master_df)),
            "master_dataset": master_df,
            "table1_ide_comparison": table1,
            "table2_condition_comparison": table2,
            "table3_task_breakdown": table3,
            "table4_human_ratings": table4_ratings,
            "table4_inter_rater_agreement": table4_agreement,
            "agreement_summary": agreement_dict,
        }

    def get_analytics_report(self, experiment_id: Optional[str] = None) -> Dict[str, Any]:
        bundle = self.generate_all_report_tables(experiment_id=experiment_id)
        return sanitize_for_json(
            {
                "experiment_id": bundle["experiment_id"],
                "success_run_count": bundle["success_run_count"],
                "table1_ide_comparison": df_to_records(bundle["table1_ide_comparison"]),
                "table2_condition_comparison": df_to_records(bundle["table2_condition_comparison"]),
                "table3_task_breakdown": df_to_records(bundle["table3_task_breakdown"]),
                "table4_human_ratings": df_to_records(bundle["table4_human_ratings"]),
                "table4_inter_rater_agreement": df_to_records(bundle["table4_inter_rater_agreement"]),
                "agreement_summary": bundle["agreement_summary"],
                "master_dataset": df_to_records(bundle["master_dataset"]),
            }
        )

    def export_reports_to_directory(self, output_dir: Path, experiment_id: Optional[str] = None) -> Dict[str, Any]:
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        bundle = self.generate_all_report_tables(experiment_id=experiment_id)

        exported_files: Dict[str, str] = {}
        row_counts: Dict[str, int] = {}
        for key, (bundle_key, prefix) in CSV_TABLE_MAP.items():
            filename = f"{prefix}.csv"
            df: pd.DataFrame = bundle[bundle_key]
            target_file = out_path / filename
            df.to_csv(target_file, index=False, encoding="utf-8-sig")
            exported_files[bundle_key] = str(target_file)
            row_counts[bundle_key] = int(len(df))

        return {
            "experiment_id": bundle["experiment_id"],
            "output_dir": str(out_path),
            "success_run_count": bundle["success_run_count"],
            "exported_files": exported_files,
            "row_counts": row_counts,
            "agreement_status": bundle["agreement_summary"].get("status", "NO_DATA"),
            "agreement_message": bundle["agreement_summary"].get("message", ""),
        }

    def build_csv_export(self, table_key: str, experiment_id: Optional[str] = None) -> tuple[bytes, str]:
        if table_key not in CSV_TABLE_MAP:
            raise ResourceNotFoundError(
                f"Không hỗ trợ bảng '{table_key}'. Hợp lệ: {', '.join(CSV_TABLE_MAP.keys())}"
            )
        exp_param = None if (not experiment_id or experiment_id.upper() == "ALL") else experiment_id
        exp_slug = (exp_param or "all").lower()
        bundle = self.generate_all_report_tables(experiment_id=exp_param)
        bundle_key, file_prefix = CSV_TABLE_MAP[table_key]
        df: pd.DataFrame = bundle[bundle_key]
        csv_bytes = df.to_csv(index=False).encode("utf-8-sig")
        return csv_bytes, f"{file_prefix}_{exp_slug}.csv"

    def build_full_json_export(self, experiment_id: Optional[str] = None) -> tuple[bytes, str]:
        exp_param = None if (not experiment_id or experiment_id.upper() == "ALL") else experiment_id
        exp_slug = (exp_param or "all").lower()
        bundle = self.generate_all_report_tables(experiment_id=exp_param)

        df_master: pd.DataFrame = bundle["master_dataset"]
        run_ids = df_master["run_id"].tolist() if not df_master.empty else []
        run_repo = RunRepository(self.db_manager, base_dir=self.base_dir)
        full_export = [run_repo.get_run_full_trace(rid) for rid in run_ids]
        json_bytes = json.dumps(full_export, indent=2, ensure_ascii=False).encode("utf-8")
        return json_bytes, f"webgenbench_full_traces_{exp_slug}.json"

    def build_markdown_export(self, experiment_id: Optional[str] = None) -> tuple[bytes, str]:
        exp_param = None if (not experiment_id or experiment_id.upper() == "ALL") else experiment_id
        exp_slug = (exp_param or "all").lower()
        bundle = self.generate_all_report_tables(experiment_id=exp_param)

        df_master: pd.DataFrame = bundle["master_dataset"]
        agr_info = bundle["agreement_summary"]
        avg_dur = float(df_master["duration_seconds"].mean()) if not df_master.empty else 0.0
        total_loc = int(df_master["total_loc"].sum()) if not df_master.empty else 0

        md_content = f"""# BÁO CÁO KẾT QUẢ THỰC NGHIỆM WEBGENBENCH

## 1. Tóm tắt phạm vi
- **Chiến dịch:** {bundle['experiment_id']}
- **Số lượt chạy SUCCESS:** {bundle['success_run_count']}
- **Thời gian thực thi trung bình:** {avg_dur:.2f}s
- **Tổng số dòng mã sinh ra:** {total_loc:,} LOC
- **Độ đồng thuận định tính (IRR):** [{agr_info.get('status')}] {agr_info.get('message')} (Mức độ: {agr_info.get('agreement_level', 'N/A')})

## 2. Bảng 1 — Đối sánh tổng hợp 3 công cụ IDE
{_df_to_markdown(bundle['table1_ide_comparison'])}

## 3. Bảng 2 — So sánh điều kiện Prompt (text_only vs text_image)
{_df_to_markdown(bundle['table2_condition_comparison'])}

## 4. Bảng 3 — Phân tích theo 8 bài toán (T01 → T08)
{_df_to_markdown(bundle['table3_task_breakdown'])}

## 5. Bảng 4 — Đánh giá định tính của con người & Độ đồng thuận
{_df_to_markdown(bundle['table4_human_ratings'])}

### Chi tiết độ đồng thuận liên đánh giá (ICC, Weighted Cohen's Kappa, Krippendorff's Alpha)
{_df_to_markdown(bundle['table4_inter_rater_agreement'])}
"""
        return md_content.encode("utf-8"), f"webgenbench_research_report_{exp_slug}.md"
