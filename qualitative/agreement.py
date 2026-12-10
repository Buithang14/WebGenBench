"""qualitative/agreement.py
Module tính toán độ tin cậy liên đánh giá (Inter-Rater Reliability / Agreement)
giữa các chuyên gia chấm điểm độc lập phục vụ báo cáo khoa học WebGenBench.

Bao gồm các chỉ số chuẩn mực:
- ICC(2,1) (Intraclass Correlation Coefficient - Two-way random, absolute agreement, single rater)
- Weighted Cohen's Kappa (quadratic / linear) & trung bình theo cặp (Light's Weighted Kappa)
- Krippendorff's Alpha (hỗ trợ nhiều hơn 2 người chấm và dữ liệu khuyết)
- Độ lệch chuẩn giữa các người chấm (Inter-Rater SD), Exact Agreement %, Within-1 Point %
- Phân loại mức độ đồng thuận theo thang chuẩn Landis & Koch (1977)
"""

from typing import Dict, Any, List, Optional, Tuple
import math
import numpy as np

from storage.db_manager import DBManager
from storage.models import Experiment, HumanRating, Run


QUALITATIVE_CRITERIA: List[Tuple[str, str]] = [
    ("layout_score", "Bố cục (Layout)"),
    ("aesthetics_score", "Thẩm mỹ (Aesthetics)"),
    ("readability_score", "Khả năng đọc (Readability)"),
    ("completeness_score", "Độ hoàn thiện (Completeness)"),
    ("average_rating", "Điểm trung bình định tính"),
]


def classify_agreement_landis_koch(value: Optional[float]) -> str:
    """Phân loại hệ số đồng thuận theo thang chuẩn Landis & Koch (1977).

    5 mức phân loại tiếng Việt chuẩn báo cáo:
    - <= 0.20 : Kém (Poor / Slight)
    - <= 0.40 : Trung bình (Fair)
    - <= 0.60 : Khá (Moderate)
    - <= 0.80 : Tốt (Substantial)
    - >  0.80 : Rất tốt (Almost Perfect)
    """
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "Chưa đủ dữ liệu"
    v = float(value)
    if v <= 0.20:
        return "Kém"
    if v <= 0.40:
        return "Trung bình"
    if v <= 0.60:
        return "Khá"
    if v <= 0.80:
        return "Tốt"
    return "Rất tốt"


def calculate_descriptive_stats(values: List[float]) -> Dict[str, float]:
    """Tính các thông số thống kê mô tả: Trung bình, Độ lệch chuẩn, Min, Max."""
    if not values:
        return {"mean": 0.0, "std": 0.0, "min": 0.0, "max": 0.0, "count": 0}
    arr = np.array(values, dtype=float)
    return {
        "mean": float(np.round(np.mean(arr), 2)),
        "std": float(np.round(np.std(arr, ddof=1) if len(arr) > 1 else 0.0, 2)),
        "min": float(np.round(np.min(arr), 2)),
        "max": float(np.round(np.max(arr), 2)),
        "count": len(arr),
    }


def calculate_sample_consensus(ratings: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Tính điểm đồng thuận cho một mẫu thử nghiệm cụ thể trên 4 tiêu chí định tính."""
    if not ratings:
        return {
            "rater_count": 0,
            "overall_avg": 0.0,
            "overall_std": 0.0,
            "layout_stats": calculate_descriptive_stats([]),
            "aesthetics_stats": calculate_descriptive_stats([]),
            "readability_stats": calculate_descriptive_stats([]),
            "completeness_stats": calculate_descriptive_stats([]),
        }

    layouts = [float(r["layout_score"]) for r in ratings]
    aesthetics = [float(r["aesthetics_score"]) for r in ratings]
    readability = [float(r["readability_score"]) for r in ratings]
    completeness = [float(r["completeness_score"]) for r in ratings]
    averages = [float(r["average_rating"]) for r in ratings]

    return {
        "rater_count": len(ratings),
        "overall_avg": round(float(np.mean(averages)), 2),
        "overall_std": round(float(np.std(averages, ddof=1) if len(averages) > 1 else 0.0), 2),
        "layout_stats": calculate_descriptive_stats(layouts),
        "aesthetics_stats": calculate_descriptive_stats(aesthetics),
        "readability_stats": calculate_descriptive_stats(readability),
        "completeness_stats": calculate_descriptive_stats(completeness),
    }


def compute_icc_2_1(matrix: np.ndarray) -> Optional[float]:
    """Tính ICC(2,1) (Two-way random-effects, absolute agreement, single rater).

    Tham số:
        matrix: Mảng 2D kích thước (n_subjects, k_raters). Các hàng có NaN sẽ bị loại bỏ.

    Trả về:
        Giá trị ICC trong [-1.0, 1.0] (làm tròn 4 chữ số thập phân) hoặc None nếu không đủ dữ liệu.
    """
    arr = np.asarray(matrix, dtype=float)
    if arr.ndim != 2:
        return None

    # Chỉ giữ các mẫu được tất cả rater trong ma trận chấm đầy đủ
    valid_rows = ~np.isnan(arr).any(axis=1)
    clean = arr[valid_rows]
    n, k = clean.shape
    if n < 2 or k < 2:
        return None

    grand_mean = float(np.mean(clean))
    row_means = np.mean(clean, axis=1)
    col_means = np.mean(clean, axis=0)

    ssr = float(k * np.sum((row_means - grand_mean) ** 2))
    ssc = float(n * np.sum((col_means - grand_mean) ** 2))
    residuals = clean - row_means[:, None] - col_means[None, :] + grand_mean
    sse = float(np.sum(residuals ** 2))

    msr = ssr / (n - 1)
    msc = ssc / (k - 1)
    mse = sse / ((n - 1) * (k - 1))

    # Trường hợp đồng thuận tuyệt đối hoàn hảo (mọi người chấm giống hệt nhau trên từng mẫu)
    if math.isclose(mse, 0.0, abs_tol=1e-12) and math.isclose(msc, 0.0, abs_tol=1e-12):
        return 1.0

    denom = msr + (k - 1) * mse + (k / n) * (msc - mse)
    if math.isclose(denom, 0.0, abs_tol=1e-12):
        return 0.0

    icc = (msr - mse) / denom
    icc = max(-1.0, min(1.0, icc))
    return round(float(icc), 4)


def compute_weighted_cohens_kappa(
    y1: List[float],
    y2: List[float],
    weights: str = "quadratic",
    categories: Optional[List[float]] = None,
) -> Optional[float]:
    """Tính Weighted Cohen's Kappa (Cohen, 1968) giữa 2 người chấm.

    Tham số:
        y1, y2: Danh sách điểm số cùng độ dài (>= 2 mẫu).
        weights: 'quadratic' (mặc định, chuẩn cho thang Likert) hoặc 'linear'.
        categories: Danh sách mức điểm thang đo; mặc định tự lấy theo thang 1..5 nếu là số nguyên 1-5.

    Trả về:
        Hệ số Kappa trong [-1.0, 1.0] hoặc None nếu chưa đủ dữ liệu.
    """
    a1 = np.asarray(y1, dtype=float)
    a2 = np.asarray(y2, dtype=float)
    if a1.ndim != 1 or a2.ndim != 1 or len(a1) != len(a2):
        return None

    mask = (~np.isnan(a1)) & (~np.isnan(a2))
    a1 = a1[mask]
    a2 = a2[mask]
    n = len(a1)
    if n < 2:
        return None

    # Làm tròn về 2 chữ số thập phân để tránh sai số dấu phẩy động khi lập bảng danh mục
    a1_r = np.round(a1, 2)
    a2_r = np.round(a2, 2)

    if categories is not None:
        cats = sorted(set(round(float(c), 2) for c in categories))
    else:
        combined = np.concatenate([a1_r, a2_r])
        is_likert_int = np.all(np.isclose(combined, np.round(combined))) and np.all((combined >= 1) & (combined <= 5))
        if is_likert_int:
            cats = [1.0, 2.0, 3.0, 4.0, 5.0]
        else:
            cats = sorted(set(float(v) for v in combined))

    c_len = len(cats)
    if c_len < 2:
        return 1.0 if np.allclose(a1_r, a2_r) else 0.0

    cat_to_idx = {val: idx for idx, val in enumerate(cats)}
    # Bổ sung nếu dữ liệu có giá trị nằm ngoài categories truyền vào
    for v in np.concatenate([a1_r, a2_r]):
        fv = float(v)
        if fv not in cat_to_idx:
            cats.append(fv)
            cats.sort()
            cat_to_idx = {val: idx for idx, val in enumerate(cats)}
            c_len = len(cats)

    obs = np.zeros((c_len, c_len), dtype=float)
    for v1, v2 in zip(a1_r, a2_r):
        obs[cat_to_idx[float(v1)], cat_to_idx[float(v2)]] += 1.0

    p_obs = obs / n
    row_marg = p_obs.sum(axis=1)
    col_marg = p_obs.sum(axis=0)
    p_exp = np.outer(row_marg, col_marg)

    power = 2 if weights == "quadratic" else 1
    cat_arr = np.asarray(cats, dtype=float)
    span = float(cat_arr[-1] - cat_arr[0])
    if span <= 0:
        return 1.0 if np.allclose(a1_r, a2_r) else 0.0

    diff_mat = np.abs(cat_arr[:, None] - cat_arr[None, :]) / span
    w_mat = diff_mat ** power

    d_obs = float(np.sum(w_mat * p_obs))
    d_exp = float(np.sum(w_mat * p_exp))

    if math.isclose(d_exp, 0.0, abs_tol=1e-12):
        return 1.0 if math.isclose(d_obs, 0.0, abs_tol=1e-12) else 0.0

    kappa = 1.0 - (d_obs / d_exp)
    kappa = max(-1.0, min(1.0, kappa))
    return round(float(kappa), 4)


def compute_krippendorff_alpha(
    matrix: np.ndarray,
    level: str = "interval",
) -> Optional[float]:
    """Tính Krippendorff's Alpha (hỗ trợ >= 2 người chấm và dữ liệu khuyết NaN).

    Tham số:
        matrix: Mảng 2D kích thước (n_units, k_raters), ô khuyết biểu diễn bằng np.nan.
        level: 'interval' (mặc định cho thang điểm Likert/liên tục) hoặc 'nominal'.

    Trả về:
        Hệ số Alpha trong [-1.0, 1.0] hoặc None nếu không đủ dữ liệu.
    """
    arr = np.asarray(matrix, dtype=float)
    if arr.ndim != 2 or arr.shape[1] < 2:
        return None

    # Lọc các đơn vị (mẫu) có ít nhất 2 người chấm
    unit_values: List[np.ndarray] = []
    for row in arr:
        vals = row[~np.isnan(row)]
        if len(vals) >= 2:
            unit_values.append(vals)

    if len(unit_values) < 2:
        return None

    all_vals = np.concatenate(unit_values)
    n_total = len(all_vals)
    if n_total < 4:
        return None

    if level == "nominal":
        obs_sum = 0.0
        for vals in unit_values:
            m_u = len(vals)
            diff_mat = (vals[:, None] != vals[None, :]).astype(float)
            obs_sum += float(np.sum(diff_mat)) / (m_u - 1)
        d_obs = obs_sum / n_total

        exp_diff = (all_vals[:, None] != all_vals[None, :]).astype(float)
        d_exp = float(np.sum(exp_diff)) / (n_total * (n_total - 1))
    else:
        # Thang interval: delta^2(a, b) = (a - b)^2
        # Với từng đơn vị: sum_{i != j} (v_i - v_j)^2 / (m_u - 1) = 2 * m_u * Var_ddof1(vals)
        obs_sum = 0.0
        for vals in unit_values:
            m_u = len(vals)
            var_u = float(np.var(vals, ddof=1))
            obs_sum += 2.0 * m_u * var_u
        d_obs = obs_sum / n_total

        # Kỳ vọng: sum_{a != b} (v_a - v_b)^2 / (N * (N - 1)) = 2 * Var_ddof1(all_vals)
        d_exp = 2.0 * float(np.var(all_vals, ddof=1))

    if math.isclose(d_exp, 0.0, abs_tol=1e-12):
        return 1.0 if math.isclose(d_obs, 0.0, abs_tol=1e-12) else 0.0

    alpha = 1.0 - (d_obs / d_exp)
    alpha = max(-1.0, min(1.0, alpha))
    return round(float(alpha), 4)


def _compute_criterion_metrics(
    matrix: np.ndarray,
    is_discrete_likert: bool = True,
) -> Dict[str, Any]:
    """Tính đầy đủ ICC(2,1), Weighted Cohen's Kappa (pairwise mean), Krippendorff's Alpha và SD cho 1 tiêu chí."""
    n_units, k_raters = matrix.shape

    # Độ lệch chuẩn giữa các người chấm trên từng mẫu (có >= 2 người chấm)
    per_sample_stds: List[float] = []
    exact_hits: List[int] = []
    within_one_hits: List[int] = []
    abs_diffs: List[float] = []

    for row in matrix:
        vals = row[~np.isnan(row)]
        if len(vals) >= 2:
            per_sample_stds.append(float(np.std(vals, ddof=1)))
            for i in range(len(vals)):
                for j in range(i + 1, len(vals)):
                    d = abs(float(vals[i]) - float(vals[j]))
                    abs_diffs.append(d)
                    exact_hits.append(1 if math.isclose(d, 0.0, abs_tol=1e-6) else 0)
                    within_one_hits.append(1 if d <= 1.0 + 1e-6 else 0)

    # 1. Krippendorff's Alpha (chấp nhận cả dữ liệu khuyết)
    alpha = compute_krippendorff_alpha(matrix, level="interval")

    # 2. ICC(2,1) trên tập con đầy đủ rater lớn nhất (>= 2 mẫu, >= 2 rater)
    icc = compute_icc_2_1(matrix)
    if icc is None and k_raters > 2:
        # Thử tìm cặp rater có nhiều mẫu chung nhất để tính ICC(2,1) nếu ma trận thưa
        best_pair_mat = None
        best_overlap = 0
        for i in range(k_raters):
            for j in range(i + 1, k_raters):
                pair = matrix[:, [i, j]]
                valid = pair[~np.isnan(pair).any(axis=1)]
                if len(valid) > best_overlap:
                    best_overlap = len(valid)
                    best_pair_mat = valid
        if best_pair_mat is not None and best_overlap >= 2:
            icc = compute_icc_2_1(best_pair_mat)

    # 3. Weighted Cohen's Kappa trung bình theo các cặp rater có >= 2 mẫu chung
    pair_kappas: List[float] = []
    cats = [1.0, 2.0, 3.0, 4.0, 5.0] if is_discrete_likert else None
    for i in range(k_raters):
        for j in range(i + 1, k_raters):
            mask = (~np.isnan(matrix[:, i])) & (~np.isnan(matrix[:, j]))
            if int(np.sum(mask)) >= 2:
                k_val = compute_weighted_cohens_kappa(
                    matrix[mask, i].tolist(),
                    matrix[mask, j].tolist(),
                    weights="quadratic",
                    categories=cats,
                )
                if k_val is not None:
                    pair_kappas.append(k_val)

    weighted_kappa = round(float(np.mean(pair_kappas)), 4) if pair_kappas else None

    # Chọn chỉ số đại diện cho phân loại Landis & Koch (ưu tiên ICC -> Alpha -> Weighted Kappa)
    primary_coeff = icc if icc is not None else (alpha if alpha is not None else weighted_kappa)
    level_label = classify_agreement_landis_koch(primary_coeff)

    return {
        "icc": icc,
        "weighted_kappa": weighted_kappa,
        "krippendorff_alpha": alpha,
        "inter_rater_std": round(float(np.mean(per_sample_stds)), 4) if per_sample_stds else 0.0,
        "mean_score_difference": round(float(np.mean(abs_diffs)), 4) if abs_diffs else 0.0,
        "exact_agreement_pct": round(float(np.mean(exact_hits) * 100.0), 1) if exact_hits else 0.0,
        "within_one_point_pct": round(float(np.mean(within_one_hits) * 100.0), 1) if within_one_hits else 0.0,
        "agreement_level": level_label,
        "multi_rated_samples_count": len(per_sample_stds),
        "rater_count": k_raters,
    }


def compute_agreement_from_records(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Tính toàn bộ độ đồng thuận liên đánh giá từ danh sách bản ghi đánh giá (không phụ thuộc CSDL)."""
    if not records:
        return {
            "status": "NO_DATA",
            "message": "Chưa có đánh giá định tính nào từ người chấm trong cơ sở dữ liệu.",
            "total_ratings": 0,
            "total_raters": 0,
            "distinct_raters_count": 0,
            "samples_rated_count": 0,
            "multi_rated_samples_count": 0,
            "exact_agreement_pct": 0.0,
            "exact_agreement_percent": 0.0,
            "within_one_point_pct": 0.0,
            "within_1_agreement_percent": 0.0,
            "mean_score_difference": 0.0,
            "inter_rater_std": 0.0,
            "overall_icc": None,
            "overall_weighted_kappa": None,
            "overall_krippendorff_alpha": None,
            "kappa_reliability_estimate": 0.0,
            "fleiss_kappa_approx": 0.0,
            "agreement_level": "Chưa đủ dữ liệu",
            "kappa_interpretation": "Chưa đủ dữ liệu",
            "per_criterion": {},
        }

    # Nhóm theo run_id (ưu tiên run_id để duy nhất; fallback blind_code)
    by_sample: Dict[str, Dict[str, Dict[str, Any]]] = {}
    raters_set = set()
    for rec in records:
        sample_key = str(rec.get("run_id") or rec.get("blind_code") or "")
        rater_id = str(rec.get("rater_id") or "").strip()
        if not sample_key or not rater_id:
            continue
        raters_set.add(rater_id)
        by_sample.setdefault(sample_key, {})[rater_id] = rec

    multi_samples = {k: v for k, v in by_sample.items() if len(v) >= 2}
    if not multi_samples:
        return {
            "status": "INSUFFICIENT_RATERS",
            "message": (
                f"Hiện có {len(records)} lượt chấm trên {len(by_sample)} mẫu "
                f"nhưng chưa có mẫu nào được từ 2 người chấm độc lập trở lên."
            ),
            "total_ratings": len(records),
            "total_raters": len(raters_set),
            "distinct_raters_count": len(raters_set),
            "samples_rated_count": len(by_sample),
            "multi_rated_samples_count": 0,
            "exact_agreement_pct": 0.0,
            "exact_agreement_percent": 0.0,
            "within_one_point_pct": 0.0,
            "within_1_agreement_percent": 0.0,
            "mean_score_difference": 0.0,
            "inter_rater_std": 0.0,
            "overall_icc": None,
            "overall_weighted_kappa": None,
            "overall_krippendorff_alpha": None,
            "kappa_reliability_estimate": 0.0,
            "fleiss_kappa_approx": 0.0,
            "agreement_level": "Chưa đủ dữ liệu",
            "kappa_interpretation": "Chưa đủ dữ liệu",
            "per_criterion": {},
        }

    # Sắp xếp danh sách mẫu và người chấm để đảm bảo tính tái lập
    sample_keys = sorted(multi_samples.keys())
    rater_ids = sorted(set(r_id for r_map in multi_samples.values() for r_id in r_map.keys()))

    per_criterion: Dict[str, Dict[str, Any]] = {}
    for field_name, label_vi in QUALITATIVE_CRITERIA:
        mat = np.full((len(sample_keys), len(rater_ids)), np.nan, dtype=float)
        for s_idx, s_key in enumerate(sample_keys):
            for r_idx, r_id in enumerate(rater_ids):
                rec = multi_samples[s_key].get(r_id)
                if rec is not None and rec.get(field_name) is not None:
                    mat[s_idx, r_idx] = float(rec[field_name])

        crit_stats = _compute_criterion_metrics(
            mat,
            is_discrete_likert=(field_name != "average_rating"),
        )
        crit_stats["criterion"] = field_name
        crit_stats["label_vi"] = label_vi
        per_criterion[field_name] = crit_stats

    # Tổng hợp trên 4 tiêu chí thành phần (thang 1-5) cho Exact % và Within-1 %
    four_keys = ["layout_score", "aesthetics_score", "readability_score", "completeness_score"]
    exact_pct = round(float(np.mean([per_criterion[k]["exact_agreement_pct"] for k in four_keys])), 1)
    within_one_pct = round(float(np.mean([per_criterion[k]["within_one_point_pct"] for k in four_keys])), 1)
    mean_diff = round(float(np.mean([per_criterion[k]["mean_score_difference"] for k in four_keys])), 2)

    avg_crit = per_criterion["average_rating"]
    overall_icc = avg_crit["icc"]
    overall_kappa = avg_crit["weighted_kappa"]
    overall_alpha = avg_crit["krippendorff_alpha"]
    overall_std = avg_crit["inter_rater_std"]

    # Nếu chỉ có đúng 1 mẫu chung (chưa đủ 2 mẫu để tính ICC/Kappa), gắn nhãn trạng thái rõ ràng
    insufficient_samples = (overall_icc is None and overall_kappa is None and overall_alpha is None)
    status_str = "INSUFFICIENT_SAMPLES" if insufficient_samples else "SUCCESS"
    if insufficient_samples:
        msg = (
            f"Mới có {len(multi_samples)} mẫu được nhiều người chấm "
            "(cần tối thiểu 2 mẫu chấm chung để tính ICC / Weighted Kappa / Krippendorff's Alpha)."
        )
    else:
        msg = (
            f"Đã tính độ đồng thuận trên {len(multi_samples)} mẫu chấm chung "
            f"bởi {len(rater_ids)} người chấm độc lập."
        )

    primary = overall_icc if overall_icc is not None else (overall_alpha if overall_alpha is not None else overall_kappa)
    level_vi = classify_agreement_landis_koch(primary)
    legacy_kappa = float(overall_kappa) if overall_kappa is not None else (float(overall_alpha) if overall_alpha is not None else 0.0)

    return {
        "status": status_str,
        "message": msg,
        "total_ratings": len(records),
        "total_raters": len(raters_set),
        "distinct_raters_count": len(raters_set),
        "samples_rated_count": len(by_sample),
        "multi_rated_samples_count": len(multi_samples),
        "exact_agreement_pct": exact_pct,
        "exact_agreement_percent": exact_pct,
        "within_one_point_pct": within_one_pct,
        "within_1_agreement_percent": within_one_pct,
        "mean_score_difference": mean_diff,
        "inter_rater_std": overall_std,
        "overall_icc": overall_icc,
        "overall_weighted_kappa": overall_kappa,
        "overall_krippendorff_alpha": overall_alpha,
        "kappa_reliability_estimate": round(legacy_kappa, 4),
        "fleiss_kappa_approx": round(legacy_kappa, 4),
        "agreement_level": level_vi,
        "kappa_interpretation": level_vi,
        "per_criterion": per_criterion,
    }


def compute_inter_rater_agreement(
    db_manager: Optional[DBManager] = None,
    experiment_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Tính toán độ đồng thuận liên đánh giá (ICC, Weighted Kappa, Krippendorff's Alpha) từ SQLite.

    Tham số:
        db_manager: Instance DBManager (mặc định dùng DB chuẩn trong config).
        experiment_id: Tên chiến dịch (ví dụ 'exp_main_144') hoặc None/'ALL' để lấy toàn bộ CSDL.
    """
    db = db_manager or DBManager()
    db.init_db()

    with db.get_session() as session:
        query = session.query(HumanRating)
        if experiment_id and experiment_id.upper() != "ALL":
            exp = session.query(Experiment).filter(Experiment.name == experiment_id).first()
            if not exp:
                return compute_agreement_from_records([])
            query = query.join(Run, HumanRating.run_id == Run.id).filter(Run.experiment_id == exp.id)

        all_ratings = query.all()
        records = [
            {
                "run_id": r.run_id,
                "blind_code": r.blind_code,
                "rater_id": r.rater_id,
                "layout_score": r.layout_score,
                "aesthetics_score": r.aesthetics_score,
                "readability_score": r.readability_score,
                "completeness_score": r.completeness_score,
                "average_rating": r.average_rating,
            }
            for r in all_ratings
        ]

    return compute_agreement_from_records(records)
