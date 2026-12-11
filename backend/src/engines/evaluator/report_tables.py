"""Pure Pandas builders for the 4 scientific report tables (Mean ± SD, Delta, 8 Tasks, Human Ratings & IRR)."""

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from common.config.loader import load_tools
from engines.evaluator.agreement import QUALITATIVE_CRITERIA, compute_agreement_from_records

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

MASTER_DATASET_COLUMNS = [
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


def get_configured_ides() -> List[Tuple[str, str]]:
    try:
        tools_cfg = load_tools()
        return [(key.lower(), info.name) for key, info in tools_cfg.tools.items()]
    except Exception:
        return [
            ("cursor", "Cursor"),
            ("windsurf", "Windsurf"),
            ("vscode", "Visual Studio Code"),
        ]


def format_mean_sd(values: List[float], decimals: int = 2) -> str:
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
    arr = np.asarray(values, dtype=float) if values else np.asarray([], dtype=float)
    arr = arr[~np.isnan(arr)]
    n = int(len(arr))
    if n == 0:
        return {"n": 0, "mean": None, "sd": None, "median": None, "min": None, "max": None, "mean_sd": "N/A"}
    mean_val = round(float(np.mean(arr)), decimals)
    sd_val = round(float(np.std(arr, ddof=1)) if n > 1 else 0.0, decimals)
    return {
        "n": n,
        "mean": mean_val,
        "sd": sd_val,
        "median": round(float(np.median(arr)), decimals),
        "min": round(float(np.min(arr)), decimals),
        "max": round(float(np.max(arr)), decimals),
        "mean_sd": f"{mean_val:.{decimals}f} ± {sd_val:.{decimals}f}",
    }


def build_table1_ide_comparison(master_df: pd.DataFrame) -> pd.DataFrame:
    configured_ides = get_configured_ides()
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
            rows.append({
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
            })
    return pd.DataFrame(rows)


def build_table2_condition_comparison(master_df: pd.DataFrame) -> pd.DataFrame:
    configured_ides = get_configured_ides()
    groups: List[Tuple[str, str, pd.DataFrame]] = [
        (ide_key, ide_label, master_df[master_df["ide_name"] == ide_key] if not master_df.empty else master_df)
        for ide_key, ide_label in configured_ides
    ]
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

            rows.append({
                "IDE": ide_label,
                "ide_key": ide_key,
                "Tiêu chí": label_vi,
                "N (text_only)": st_text["n"],
                "text_only (Mean ± SD)": st_text["mean_sd"],
                "N (text_image)": st_img["n"],
                "text_image (Mean ± SD)": st_img["mean_sd"],
                "Delta (text_image - text_only)": delta_val,
                "Chênh lệch Δ": delta_str,
            })
    return pd.DataFrame(rows)


def build_table3_task_breakdown(master_df: pd.DataFrame, task_map: Optional[Dict[str, str]] = None) -> pd.DataFrame:
    configured_ides = get_configured_ides()
    resolved_tasks = dict(task_map or {})
    if not resolved_tasks:
        for i in range(1, 9):
            resolved_tasks[f"T0{i}"] = f"T0{i}"
    if not master_df.empty:
        for _, row in master_df[["task_id", "task_name"]].drop_duplicates().iterrows():
            resolved_tasks.setdefault(str(row["task_id"]), str(row["task_name"]))

    rows: List[Dict[str, Any]] = []
    for task_id in sorted(resolved_tasks.keys()):
        sub_task = master_df[master_df["task_id"] == task_id] if not master_df.empty else master_df
        overall_vals = sub_task["weighted_total_score"].dropna().tolist() if not sub_task.empty else []
        record: Dict[str, Any] = {
            "Task ID": task_id,
            "Tên bài toán": resolved_tasks[task_id],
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


def build_table4_human_ratings_from_records(
    rating_rows: List[Dict[str, Any]],
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    configured_ides = get_configured_ides()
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
        summary_rows.append({
            "IDE": ide_label,
            "ide_key": ide_key,
            "Số lượt chấm (N)": n_ratings,
            "Số mẫu đánh giá": n_samples,
            "Layout (Mean ± SD)": format_mean_sd(sub["layout_score"].tolist(), 2) if n_ratings > 0 else "N/A",
            "Aesthetics (Mean ± SD)": format_mean_sd(sub["aesthetics_score"].tolist(), 2) if n_ratings > 0 else "N/A",
            "Readability (Mean ± SD)": format_mean_sd(sub["readability_score"].tolist(), 2) if n_ratings > 0 else "N/A",
            "Completeness (Mean ± SD)": format_mean_sd(sub["completeness_score"].tolist(), 2) if n_ratings > 0 else "N/A",
            "Điểm TB định tính (Mean ± SD)": format_mean_sd(sub["average_rating"].tolist(), 2) if n_ratings > 0 else "N/A",
        })

    table4_ratings_df = pd.DataFrame(summary_rows)
    agreement_dict = compute_agreement_from_records(rating_rows)
    per_crit = agreement_dict.get("per_criterion", {})

    agr_rows: List[Dict[str, Any]] = []
    for field_name, label_vi in QUALITATIVE_CRITERIA:
        cinfo = per_crit.get(field_name)
        if cinfo:
            agr_rows.append({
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
            })
        else:
            agr_rows.append({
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
            })

    return table4_ratings_df, pd.DataFrame(agr_rows), agreement_dict
