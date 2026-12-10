import streamlit as st
import pandas as pd
import json
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from storage.db_manager import DBManager
from scoring.report_stats import (
    generate_all_report_tables,
    list_available_experiments,
)
from dashboard.theme import (
    apply_m3_theme,
    m3_header,
    m3_card,
    m3_banner,
)
from dashboard.icons import get_svg

st.set_page_config(page_title="Xuất Dữ Liệu - WebGenBench (M3)", page_icon=":material/download:", layout="wide")
apply_m3_theme()

m3_header(
    title="Trung Tâm Xuất Dữ Liệu & Báo Cáo Khoa Học (Export Center)",
    icon_name="download",
)

db = DBManager()
db.init_db()

available_exps = list_available_experiments(db)
exp_options = ["ALL"] + available_exps
selected_exp_opt = st.selectbox(
    "Chọn phạm vi chiến dịch xuất báo cáo (chỉ tổng hợp lượt SUCCESS):",
    options=exp_options,
    format_func=lambda x: "Toàn bộ lượt SUCCESS trong CSDL (ALL)" if x == "ALL" else f"Chiến dịch: {x}",
    key="export_experiment_selector",
)
exp_param = None if selected_exp_opt == "ALL" else selected_exp_opt
exp_slug = (exp_param or "all").lower()

bundle = generate_all_report_tables(db_manager=db, experiment_id=exp_param)
df_master: pd.DataFrame = bundle["master_dataset"]
df_t1: pd.DataFrame = bundle["table1_ide_comparison"]
df_t2: pd.DataFrame = bundle["table2_condition_comparison"]
df_t3: pd.DataFrame = bundle["table3_task_breakdown"]
df_t4: pd.DataFrame = bundle["table4_human_ratings"]
df_irr: pd.DataFrame = bundle["table4_inter_rater_agreement"]
agr_info = bundle["agreement_summary"]

col_info1, col_info2, col_info3 = st.columns(3)
with col_info1:
    m3_card(
        value=str(bundle["success_run_count"]),
        label="Lượt SUCCESS hợp lệ",
        secondary=f"Phạm vi: {bundle['experiment_id']}",
        badge="Filtered",
        badge_type="primary",
        icon_name="task",
    )
with col_info2:
    m3_card(
        value="4 Bảng + Master",
        label="Bộ bảng khoa học",
        secondary="Mean ± SD, Δ, 8 Tasks, IRR",
        badge="Word / Excel",
        badge_type="success",
        icon_name="analytics",
    )
with col_info3:
    m3_card(
        value="UTF-8-SIG",
        label="Mã hóa tiếng Việt",
        secondary="Mở trực tiếp trên MS Excel",
        badge="Excel Ready",
        badge_type="neutral",
        icon_name="check_circle",
    )

st.markdown("<br>", unsafe_allow_html=True)

# Khu vực 1: Tải trực tiếp 4 Bảng Báo Cáo Khoa Học (.CSV UTF-8-SIG)
st.markdown(
    f"""
    <div style="display:flex; align-items:center; gap:8px; margin-bottom:10px;">
        {get_svg("table", size=20, color="#0B57D0")}
        <span style="font-weight:700; font-size:1.1rem; color:#1F1F1F;">1. Tải Trực Tiếp 4 Bảng Thống Kê Báo Cáo Khoa Học (.CSV UTF-8-SIG)</span>
    </div>
    """,
    unsafe_allow_html=True,
)

c_b1, c_b2, c_b3 = st.columns(3)
with c_b1:
    st.download_button(
        label="Bảng 1: Đối sánh 3 IDE (Mean ± SD)",
        data=df_t1.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"table1_ide_comparison_{exp_slug}.csv",
        mime="text/csv",
        icon=":material/download:",
        use_container_width=True,
        key="exp_dl_t1",
    )
with c_b2:
    st.download_button(
        label="Bảng 2: Text-only vs Text+Image (Δ)",
        data=df_t2.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"table2_condition_comparison_{exp_slug}.csv",
        mime="text/csv",
        icon=":material/download:",
        use_container_width=True,
        key="exp_dl_t2",
    )
with c_b3:
    st.download_button(
        label="Bảng 3: Phân tích 8 bài toán (T01–T08)",
        data=df_t3.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"table3_task_breakdown_{exp_slug}.csv",
        mime="text/csv",
        icon=":material/download:",
        use_container_width=True,
        key="exp_dl_t3",
    )

c_b4, c_b5, c_b6 = st.columns(3)
with c_b4:
    st.download_button(
        label="Bảng 4a: Human Ratings theo IDE",
        data=df_t4.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"table4_human_ratings_{exp_slug}.csv",
        mime="text/csv",
        icon=":material/download:",
        use_container_width=True,
        key="exp_dl_t4",
    )
with c_b5:
    st.download_button(
        label="Bảng 4b: Độ đồng thuận (ICC / Kappa / Alpha)",
        data=df_irr.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"table4_inter_rater_agreement_{exp_slug}.csv",
        mime="text/csv",
        icon=":material/download:",
        use_container_width=True,
        key="exp_dl_irr",
    )
with c_b6:
    st.download_button(
        label="Dữ liệu gốc đầy đủ (master_dataset.csv)",
        data=df_master.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"master_dataset_{exp_slug}.csv",
        mime="text/csv",
        type="primary",
        icon=":material/download:",
        use_container_width=True,
        key="exp_dl_master",
    )

st.markdown("<br>", unsafe_allow_html=True)

# Khu vực 2: Xuất Hồ sơ JSON đầy đủ & Báo cáo Markdown khóa luận
st.markdown(
    f"""
    <div style="display:flex; align-items:center; gap:8px; margin-bottom:10px;">
        {get_svg("task", size=20, color="#0B57D0")}
        <span style="font-weight:700; font-size:1.1rem; color:#1F1F1F;">2. Xuất Hồ Sơ Truy Vết (.JSON) & Báo Cáo Tổng Hợp (.MD)</span>
    </div>
    """,
    unsafe_allow_html=True,
)

col_json, col_md = st.columns(2)

with col_json:
    run_ids = df_master["run_id"].tolist() if not df_master.empty else []
    full_export = [db.get_run_full_trace(rid) for rid in run_ids]
    json_bytes = json.dumps(full_export, indent=2, ensure_ascii=False).encode("utf-8")
    st.download_button(
        label=f"Tải Toàn Bộ Hồ Sơ Truy Vết ({len(full_export)} lượt SUCCESS .JSON)",
        data=json_bytes,
        file_name=f"webgenbench_full_traces_{exp_slug}.json",
        mime="application/json",
        icon=":material/download:",
        use_container_width=True,
        key="exp_dl_json",
    )

with col_md:
    def _df_to_md(frame: pd.DataFrame) -> str:
        clean_df = frame.drop(columns=["ide_key"], errors="ignore")
        try:
            return clean_df.to_markdown(index=False)
        except Exception:
            return clean_df.to_string(index=False)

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
{_df_to_md(df_t1)}

## 3. Bảng 2 — So sánh điều kiện Prompt (text_only vs text_image)
{_df_to_md(df_t2)}

## 4. Bảng 3 — Phân tích theo 8 bài toán (T01 → T08)
{_df_to_md(df_t3)}

## 5. Bảng 4 — Đánh giá định tính của con người & Độ đồng thuận
{_df_to_md(df_t4)}

### Chi tiết độ đồng thuận liên đánh giá (ICC, Weighted Cohen's Kappa, Krippendorff's Alpha)
{_df_to_md(df_irr)}
"""
    st.download_button(
        label="Tải Báo Cáo Tổng Hợp Chuẩn Khóa Luận (.MD)",
        data=md_content.encode("utf-8"),
        file_name=f"webgenbench_research_report_{exp_slug}.md",
        mime="text/markdown",
        icon=":material/download:",
        use_container_width=True,
        key="exp_dl_md",
    )

st.divider()

# Xem trước bảng dữ liệu phẳng master_dataset
st.markdown(
    f"""
    <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">
        {get_svg("visibility", size=20, color="#0B57D0")}
        <span style="font-weight:700; font-size:1.1rem; color:#1F1F1F;">Xem Trước Bảng Dữ Liệu Gốc (master_dataset.csv — {len(df_master)} dòng)</span>
    </div>
    """,
    unsafe_allow_html=True,
)
if df_master.empty:
    m3_banner("Chưa có lượt SUCCESS nào trong phạm vi đã chọn.", banner_type="warning", icon_name="warning")
else:
    st.dataframe(df_master, use_container_width=True, hide_index=True)
