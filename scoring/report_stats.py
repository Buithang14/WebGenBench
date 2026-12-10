"""scoring/report_stats.py
Bộ tổng hợp 4 bảng thống kê báo cáo khoa học chuẩn bài báo / khóa luận cho WebGenBench.

Truy vấn trực tiếp từ SQLite (lọc các lượt SUCCESS, hỗ trợ lọc theo experiment_id hoặc toàn bộ CSDL)
và xuất ra các tệp .CSV mã hóa UTF-8-SIG (tương thích hoàn toàn Microsoft Excel không lỗi tiếng Việt).
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

from config.loader import load_tools
from qualitative.agreement import QUALITATIVE_CRITERIA, compute_inter_rater_agreement
from storage.db_manager import DBManager
from storage.models import Experiment, HumanRating, Run, Task


REPORT_INDICATORS: List[Tuple[str, str, int]] = [
    ("weighted_total_score", "Điểm tổng hợp (/100)", 2),
    ("html_validity_score", "HTML Validity", 2),
    ("accessibility_score", "Accessibility", 2),
    ("responsive_score", "Responsive", 2),
    ("design_similarity_score", "Design Similarity", 2),
    ("code_quality_score", "Code Quality", 2),
    ("runtime_cleanliness_score", "Runtime Cleanliness", 2),
    ("duration_seconds", "Thời gian sinh code (s)", 2),
    ("total_loc", "Số dòng code (LOC)", 1),
]


def format_mean_sd(values: List[float], decimals: int = 2) -> str:
    """Định dạng chuỗi chuẩn khoa học 'Mean ± SD' (trả về 'N/A' nếu rỗng)."""
    if not values:
        return "N/A"
    arr = np.asarray(values, dtype=float)
    arr = arr[~np.isnan(arr)]
    if len(arr) == 0:
        return "N/A"
    mean_val = float(np.mean(arr))
    sd_val = float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0
    return f"{mean_val:.{decimals}f} ± {sd_val:.{decimals}f}"


def compute_summary_numbers(values: List[float], decimals: int = 2) -> Dict[str, Any]:
    """Tính N, Mean, SD, Median, Min, Max và chuỗi 'Mean ± SD'."""
    arr = np.asarray(values, dtype=float) if values else np.asarray([], dtype=float)
    arr = arr[~np.isnan(arr)]
    n = int(len(arr))
    if n == 0:
        return {
            "n": 0,
            "mean": None,
            "sd": None,
            "median": None,
            "min": None,
            "max": None,
            "mean_sd": "N/A",
        }
    mean_val = round(float(np.mean(arr)), decimals)
    sd_val = round(float(np.std(arr, ddof=1)) if n > 1 else 0.0, decimals)
    median_val = round(float(np.median(arr)), decimals)
    min_val = round(float(np.min(arr)), decimals)
    max_val = round(float(np.max(arr)), decimals)
    return {
        "n": n,
        "mean": mean_val,
        "sd": sd_val,
        "median": median_val,
        "min": min_val,
        "max": max_val,
        "mean_sd": f"{mean_val:.{decimals}f} ± {sd_val:.{decimals}f}",
    }


def _get_configured_ides() -> List[Tuple[str, str]]:
    """Đọc danh sách và nhãn hiển thị 3 IDE chuẩn từ config/tools.yaml."""
    try:
        tools_cfg = load_tools()
        return [(key.lower(), info.name) for key, info in tools_cfg.tools.items()]
    except Exception:
        return [
            ("cursor", "Cursor"),
            ("windsurf", "Windsurf"),
            ("vscode", "Visual Studio Code"),
        ]


def list_available_experiments(db_manager: Optional[DBManager] = None) -> List[str]:
    """Trả về danh sách tên chiến dịch (experiments) hiện có trong CSDL."""
    db = db_manager or DBManager()
    db.init_db()
    with db.get_session() as session:
        exps = session.query(Experiment).order_by(Experiment.id.asc()).all()
        return [e.name for e in exps]


def load_master_dataset(
    db_manager: Optional[DBManager] = None,
    experiment_id: Optional[str] = None,
    success_only: bool = True,
) -> pd.DataFrame:
    """Nạp bảng dữ liệu phẳng tổng hợp (master_dataset) từ SQLite.

    Tham số:
        db_manager: Instance DBManager (mặc định dùng DB trong config).
        experiment_id: Tên chiến dịch (ví dụ 'exp_main_144') hoặc None/'ALL' để lấy toàn bộ CSDL.
        success_only: Mặc định True — chỉ lấy các lượt chạy status == 'SUCCESS' để tránh sai lệch điểm số.
    """
    db = db_manager or DBManager()
    db.init_db()
    ide_label_map = dict(_get_configured_ides())

    columns = [
        "run_id",
        "experiment_name",
        "ide_name",
        "ide_label",
        "agent_name",
        "model_name",
        "ide_version",
        "task_id",
        "task_name",
        "prompt_condition",
        "repetition_num",
        "blind_code",
        "status",
        "duration_seconds",
        "total_loc",
        "file_count",
        "html_validity_score",
        "accessibility_score",
        "responsive_score",
        "design_similarity_score",
        "code_quality_score",
        "runtime_cleanliness_score",
        "weighted_total_score",
        "start_time",
    ]

    with db.get_session() as session:
        query = session.query(Run)
        if experiment_id and experiment_id.upper() != "ALL":
            exp = session.query(Experiment).filter(Experiment.name == experiment_id).first()
            if not exp:
                return pd.DataFrame(columns=columns)
            query = query.filter(Run.experiment_id == exp.id)

        if success_only:
            query = query.filter(Run.status == "SUCCESS")

        runs = query.order_by(Run.ide_name.asc(), Run.task_id.asc(), Run.prompt_condition.asc(), Run.repetition_num.asc()).all()
        records: List[Dict[str, Any]] = []

        for r in runs:
            # Ưu tiên điểm từ bảng scores; fallback sang automatic_metrics nếu chưa có score row
            am_map = {am.metric_name: float(am.raw_score) for am in r.automatic_metrics}
            if r.score is not None:
                html_s = float(r.score.html_validity_score)
                a11y_s = float(r.score.accessibility_score)
                resp_s = float(r.score.responsive_score)
                des_s = float(r.score.design_similarity_score)
                code_s = float(r.score.code_quality_score)
                run_s = float(r.score.runtime_cleanliness_score)
                tot_s = float(r.score.weighted_total_score)
            else:
                html_s = am_map.get("html_validity", 0.0)
                a11y_s = am_map.get("accessibility", 0.0)
                resp_s = am_map.get("responsive", 0.0)
                des_s = am_map.get("design_similarity", 0.0)
                code_s = am_map.get("code_quality", 0.0)
                run_s = am_map.get("runtime_cleanliness", 0.0)
                tot_s = 0.0

            ide_key = (r.ide_name or "").lower()
            records.append(
                {
                    "run_id": r.id,
                    "experiment_name": r.experiment.name if r.experiment else "standalone",
                    "ide_name": ide_key,
                    "ide_label": ide_label_map.get(ide_key, ide_key.upper()),
                    "agent_name": r.agent_name or "",
                    "model_name": r.model_name or "",
                    "ide_version": r.ide_version or "",
                    "task_id": r.task_id,
                    "task_name": r.task.name if r.task else r.task_id,
                    "prompt_condition": r.prompt_condition,
                    "repetition_num": r.repetition_num or 1,
                    "blind_code": r.blind_code or "",
                    "status": r.status,
                    "duration_seconds": round(float(r.duration_seconds or 0.0), 2),
                    "total_loc": int(r.project.total_lines_of_code) if r.project else 0,
                    "file_count": int(r.project.file_count) if r.project else 0,
                    "html_validity_score": round(html_s, 2),
                    "accessibility_score": round(a11y_s, 2),
                    "responsive_score": round(resp_s, 2),
                    "design_similarity_score": round(des_s, 2),
                    "code_quality_score": round(code_s, 2),
                    "runtime_cleanliness_score": round(run_s, 2),
                    "weighted_total_score": round(tot_s, 2),
                    "start_time": r.start_time or "",
                }
            )

    return pd.DataFrame(records, columns=columns)


def build_table1_ide_comparison(master_df: pd.DataFrame) -> pd.DataFrame:
    """Bảng 1 — Đối sánh tổng hợp 3 công cụ IDE (Cursor vs Windsurf vs VS Code).

    Trả về bảng chứa Mean ± SD, Mean, SD, Median, Min, Max, N cho:
    Điểm tổng hợp, 6 tiêu chí thành phần, Thời gian sinh code (s) và Số dòng code (LOC).
    """
    configured_ides = _get_configured_ides()
    ide_order = [k for k, _ in configured_ides]
    ide_labels = dict(configured_ides)

    if not master_df.empty:
        for extra in sorted(master_df["ide_name"].dropna().unique().tolist()):
            if extra not in ide_order:
                ide_order.append(extra)
                ide_labels[extra] = extra.upper()

    rows: List[Dict[str, Any]] = []
    for ide_key in ide_order:
        sub = master_df[master_df["ide_name"] == ide_key] if not master_df.empty else master_df
        for col_name, label_vi, dec in REPORT_INDICATORS:
            vals = sub[col_name].dropna().tolist() if (not sub.empty and col_name in sub.columns) else []
            st = compute_summary_numbers(vals, decimals=dec)
            rows.append(
                {
                    "IDE": ide_labels.get(ide_key, ide_key.upper()),
                    "ide_key": ide_key,
                    "Tiêu chí": label_vi,
                    "N": st["n"],
                    "Mean ± SD": st["mean_sd"],
                    "Mean": st["mean"],
                    "SD": st["sd"],
                    "Median": st["median"],
                    "Min": st["min"],
                    "Max": st["max"],
                }
            )

    return pd.DataFrame(rows)


def build_table2_condition_comparison(master_df: pd.DataFrame) -> pd.DataFrame:
    """Bảng 2 — So sánh 2 điều kiện đầu vào (text_only vs text_image) và mức chênh lệch Delta."""
    configured_ides = _get_configured_ides()
    groups: List[Tuple[str, str, pd.DataFrame]] = []

    for ide_key, ide_label in configured_ides:
        sub = master_df[master_df["ide_name"] == ide_key] if not master_df.empty else master_df
        groups.append((ide_key, ide_label, sub))

    # Thêm dòng tổng hợp toàn hệ thống (Overall)
    groups.append(("overall", "Tất cả IDE (Overall)", master_df))

    rows: List[Dict[str, Any]] = []
    for ide_key, ide_label, sub in groups:
        df_text = sub[sub["prompt_condition"] == "text_only"] if not sub.empty else sub
        df_img = sub[sub["prompt_condition"] == "text_image"] if not sub.empty else sub

        for col_name, label_vi, dec in REPORT_INDICATORS:
            vals_text = df_text[col_name].dropna().tolist() if (not df_text.empty and col_name in df_text.columns) else []
            vals_img = df_img[col_name].dropna().tolist() if (not df_img.empty and col_name in df_img.columns) else []

            st_text = compute_summary_numbers(vals_text, decimals=dec)
            st_img = compute_summary_numbers(vals_img, decimals=dec)

            if st_text["mean"] is not None and st_img["mean"] is not None:
                delta_val = round(st_img["mean"] - st_text["mean"], dec)
                delta_str = f"{delta_val:+.{dec}f}"
            else:
                delta_val = None
                delta_str = "N/A"

            rows.append(
                {
                    "IDE": ide_label,
                    "ide_key": ide_key,
                    "Tiêu chí": label_vi,
                    "N (text_only)": st_text["n"],
                    "text_only (Mean ± SD)": st_text["mean_sd"],
                    "N (text_image)": st_img["n"],
                    "text_image (Mean ± SD)": st_img["mean_sd"],
                    "Delta (text_image - text_only)": delta_val,
                    "Chênh lệch Δ": delta_str,
                }
            )

    return pd.DataFrame(rows)


def build_table3_task_breakdown(
    master_df: pd.DataFrame,
    db_manager: Optional[DBManager] = None,
) -> pd.DataFrame:
    """Bảng 3 — Phân tích điểm tổng hợp (Mean ± SD) theo 8 bài toán (T01 -> T08) và từng IDE."""
    configured_ides = _get_configured_ides()
    task_map: Dict[str, str] = {}

    if db_manager is not None:
        with db_manager.get_session() as session:
            for t in session.query(Task).order_by(Task.task_id.asc()).all():
                task_map[t.task_id] = t.name

    # Bảo đảm có đủ T01..T08 (hoặc toàn bộ task hiện diện trong DB / master_df)
    if not task_map:
        for i in range(1, 9):
            task_map[f"T0{i}"] = f"T0{i}"
    if not master_df.empty:
        for _, row in master_df[["task_id", "task_name"]].drop_duplicates().iterrows():
            task_map.setdefault(str(row["task_id"]), str(row["task_name"]))

    rows: List[Dict[str, Any]] = []
    for task_id in sorted(task_map.keys()):
        sub_task = master_df[master_df["task_id"] == task_id] if not master_df.empty else master_df
        overall_vals = sub_task["weighted_total_score"].dropna().tolist() if not sub_task.empty else []

        record: Dict[str, Any] = {
            "Task ID": task_id,
            "Tên bài toán": task_map[task_id],
            "Tổng N": len(overall_vals),
        }

        for ide_key, ide_label in configured_ides:
            sub_ide = sub_task[sub_task["ide_name"] == ide_key] if not sub_task.empty else sub_task
            vals = sub_ide["weighted_total_score"].dropna().tolist() if not sub_ide.empty else []
            record[f"{ide_label} (Mean ± SD)"] = format_mean_sd(vals, decimals=2)
            record[f"{ide_label} (N)"] = len(vals)

        record["Trung bình chung (Mean ± SD)"] = format_mean_sd(overall_vals, decimals=2)
        rows.append(record)

    return pd.DataFrame(rows)


def build_table4_human_ratings(
    db_manager: Optional[DBManager] = None,
    experiment_id: Optional[str] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """Bảng 4 — Tổng hợp đánh giá định tính của con người (giải mã blind_code -> ide_name) và độ đồng thuận.

    Trả về bộ 3:
        (table4_ratings_df, table4_agreement_df, agreement_dict)
    """
    db = db_manager or DBManager()
    db.init_db()
    configured_ides = _get_configured_ides()
    ide_labels = dict(configured_ides)

    with db.get_session() as session:
        query = session.query(HumanRating, Run).join(Run, HumanRating.run_id == Run.id)
        if experiment_id and experiment_id.upper() != "ALL":
            exp = session.query(Experiment).filter(Experiment.name == experiment_id).first()
            if exp:
                query = query.filter(Run.experiment_id == exp.id)
            else:
                query = query.filter(False)

        joined = query.all()
        rating_rows: List[Dict[str, Any]] = []
        for hr, run in joined:
            ide_key = (run.ide_name or "").lower()
            rating_rows.append(
                {
                    "run_id": run.id,
                    "blind_code": hr.blind_code or run.blind_code or "",
                    "ide_name": ide_key,
                    "ide_label": ide_labels.get(ide_key, ide_key.upper()),
                    "rater_id": hr.rater_id,
                    "layout_score": float(hr.layout_score),
                    "aesthetics_score": float(hr.aesthetics_score),
                    "readability_score": float(hr.readability_score),
                    "completeness_score": float(hr.completeness_score),
                    "average_rating": float(hr.average_rating),
                }
            )

    df_hr = pd.DataFrame(rating_rows)

    summary_rows: List[Dict[str, Any]] = []
    groups: List[Tuple[str, str]] = list(configured_ides) + [("overall", "Tất cả IDE (Overall)")]
    for ide_key, ide_label in groups:
        if df_hr.empty:
            sub = df_hr
        elif ide_key == "overall":
            sub = df_hr
        else:
            sub = df_hr[df_hr["ide_name"] == ide_key]

        n_ratings = int(len(sub))
        n_samples = int(sub["run_id"].nunique()) if n_ratings > 0 else 0
        summary_rows.append(
            {
                "IDE": ide_label,
                "ide_key": ide_key,
                "Số lượt chấm (N)": n_ratings,
                "Số mẫu đánh giá": n_samples,
                "Layout (Mean ± SD)": format_mean_sd(sub["layout_score"].tolist(), 2) if n_ratings > 0 else "N/A",
                "Aesthetics (Mean ± SD)": format_mean_sd(sub["aesthetics_score"].tolist(), 2) if n_ratings > 0 else "N/A",
                "Readability (Mean ± SD)": format_mean_sd(sub["readability_score"].tolist(), 2) if n_ratings > 0 else "N/A",
                "Completeness (Mean ± SD)": format_mean_sd(sub["completeness_score"].tolist(), 2) if n_ratings > 0 else "N/A",
                "Điểm TB định tính (Mean ± SD)": format_mean_sd(sub["average_rating"].tolist(), 2) if n_ratings > 0 else "N/A",
            }
        )

    table4_ratings_df = pd.DataFrame(summary_rows)

    # Bảng chỉ số độ đồng thuận chi tiết từng tiêu chí từ qualitative/agreement.py
    agreement_dict = compute_inter_rater_agreement(db_manager=db, experiment_id=experiment_id)
    per_crit = agreement_dict.get("per_criterion", {})

    agr_rows: List[Dict[str, Any]] = []
    for field_name, label_vi in QUALITATIVE_CRITERIA:
        cinfo = per_crit.get(field_name)
        if cinfo:
            agr_rows.append(
                {
                    "Tiêu chí": label_vi,
                    "Số mẫu chấm chung": cinfo["multi_rated_samples_count"],
                    "Số người chấm": cinfo["rater_count"],
                    "ICC(2,1)": cinfo["icc"] if cinfo["icc"] is not None else "N/A",
                    "Weighted Cohen's Kappa": cinfo["weighted_kappa"] if cinfo["weighted_kappa"] is not None else "N/A",
                    "Krippendorff's Alpha": cinfo["krippendorff_alpha"] if cinfo["krippendorff_alpha"] is not None else "N/A",
                    "SD giữa người chấm": cinfo["inter_rater_std"],
                    "Exact Agreement (%)": cinfo["exact_agreement_pct"],
                    "Within-1 Point (%)": cinfo["within_one_point_pct"],
                    "Mức độ đồng thuận (Landis & Koch)": cinfo["agreement_level"],
                }
            )
        else:
            agr_rows.append(
                {
                    "Tiêu chí": label_vi,
                    "Số mẫu chấm chung": 0,
                    "Số người chấm": agreement_dict.get("total_raters", 0),
                    "ICC(2,1)": "N/A",
                    "Weighted Cohen's Kappa": "N/A",
                    "Krippendorff's Alpha": "N/A",
                    "SD giữa người chấm": 0.0,
                    "Exact Agreement (%)": 0.0,
                    "Within-1 Point (%)": 0.0,
                    "Mức độ đồng thuận (Landis & Koch)": "Chưa đủ dữ liệu",
                }
            )

    table4_agreement_df = pd.DataFrame(agr_rows)
    return table4_ratings_df, table4_agreement_df, agreement_dict


def generate_all_report_tables(
    db_manager: Optional[DBManager] = None,
    experiment_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Tổng hợp đầy đủ 4 bảng báo cáo khoa học + master_dataset + thông tin độ đồng thuận."""
    db = db_manager or DBManager()
    db.init_db()

    master_df = load_master_dataset(db_manager=db, experiment_id=experiment_id, success_only=True)
    table1 = build_table1_ide_comparison(master_df)
    table2 = build_table2_condition_comparison(master_df)
    table3 = build_table3_task_breakdown(master_df, db_manager=db)
    table4_ratings, table4_agreement, agreement_dict = build_table4_human_ratings(
        db_manager=db,
        experiment_id=experiment_id,
    )

    return {
        "experiment_id": experiment_id or "ALL",
        "success_run_count": int(len(master_df)),
        "master_dataset": master_df,
        "table1_ide_comparison": table1,
        "table2_condition_comparison": table2,
        "table3_task_breakdown": table3,
        "table4_human_ratings": table4_ratings,
        "table4_inter_rater_agreement": table4_agreement,
        "agreement_summary": agreement_dict,
    }


def export_research_reports(
    output_dir: Path,
    db_manager: Optional[DBManager] = None,
    experiment_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Xuất toàn bộ 4 bảng báo cáo khoa học cùng master_dataset.csv ra thư mục đích (UTF-8-SIG)."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    bundle = generate_all_report_tables(db_manager=db_manager, experiment_id=experiment_id)

    csv_targets = [
        ("table1_ide_comparison", "table1_ide_comparison.csv"),
        ("table2_condition_comparison", "table2_condition_comparison.csv"),
        ("table3_task_breakdown", "table3_task_breakdown.csv"),
        ("table4_human_ratings", "table4_human_ratings.csv"),
        ("table4_inter_rater_agreement", "table4_inter_rater_agreement.csv"),
        ("master_dataset", "master_dataset.csv"),
    ]

    exported_files: Dict[str, str] = {}
    row_counts: Dict[str, int] = {}

    for key, filename in csv_targets:
        df: pd.DataFrame = bundle[key]
        target_file = out_path / filename
        df.to_csv(target_file, index=False, encoding="utf-8-sig")
        exported_files[key] = str(target_file)
        row_counts[key] = int(len(df))

    return {
        "experiment_id": bundle["experiment_id"],
        "output_dir": str(out_path),
        "success_run_count": bundle["success_run_count"],
        "exported_files": exported_files,
        "row_counts": row_counts,
        "agreement_status": bundle["agreement_summary"].get("status", "NO_DATA"),
        "agreement_message": bundle["agreement_summary"].get("message", ""),
    }
