import streamlit as st
import pandas as pd
import plotly.express as px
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
    m3_plotly_layout,
    M3_PALETTE,
)
from dashboard.icons import get_svg

st.set_page_config(page_title="Phân Tích & So Sánh - WebGenBench (M3)", page_icon=":material/analytics:", layout="wide")
apply_m3_theme()

m3_header(
    title="Phân Tích & So Sánh Nghiên Cứu (Analytics & Scientific Reports)",
    icon_name="analytics",
)

db = DBManager()
db.init_db()

# 1. Chọn phạm vi chiến dịch (All hoặc chiến dịch cụ thể như exp_main_144)
available_exps = list_available_experiments(db)
exp_options = ["ALL"] + available_exps

col_exp, col_info = st.columns([2, 3])
with col_exp:
    selected_exp_opt = st.selectbox(
        "Phạm vi chiến dịch phân tích (chỉ tính các lượt SUCCESS):",
        options=exp_options,
        format_func=lambda x: "Tất cả lượt SUCCESS trong CSDL (ALL)" if x == "ALL" else f"Chiến dịch: {x}",
        key="analytics_experiment_selector",
    )

exp_param = None if selected_exp_opt == "ALL" else selected_exp_opt
report_bundle = generate_all_report_tables(db_manager=db, experiment_id=exp_param)
master_df: pd.DataFrame = report_bundle["master_dataset"]
agreement_stats = report_bundle["agreement_summary"]

with col_info:
    st.markdown("<div style='height:26px;'></div>", unsafe_allow_html=True)
    m3_banner(
        f"Đang phân tích <b>{report_bundle['success_run_count']} lượt SUCCESS</b> thuộc phạm vi <b>{report_bundle['experiment_id']}</b> "
        f"(tự động loại trừ các lượt PENDING / FAILED / TIMEOUT để tránh sai lệch thống kê).",
        banner_type="info",
        icon_name="info",
    )

# Bộ lọc sidebar cho các biểu đồ trực quan
df_detail = pd.DataFrame()
if not master_df.empty:
    all_tasks = sorted(master_df["task_id"].dropna().unique().tolist())
    all_ides = sorted(master_df["ide_name"].dropna().unique().tolist())
    all_conditions = sorted(master_df["prompt_condition"].dropna().unique().tolist())

    with st.sidebar.expander("Bộ Lọc Biểu Đồ", expanded=False):
        selected_tasks = st.multiselect(
            "Lọc theo Bài tập (Task):",
            options=all_tasks,
            default=all_tasks,
            key="analytics_filter_tasks",
        )
        selected_ides = st.multiselect(
            "Lọc theo IDE:",
            options=all_ides,
            default=all_ides,
            key="analytics_filter_ides",
        )
        selected_conditions = st.multiselect(
            "Lọc theo Điều kiện:",
            options=all_conditions,
            default=all_conditions,
            key="analytics_filter_conditions",
        )

    filtered_df = master_df[
        master_df["task_id"].isin(selected_tasks)
        & master_df["ide_name"].isin(selected_ides)
        & master_df["prompt_condition"].isin(selected_conditions)
    ].copy()

    if len(filtered_df) < len(master_df):
        st.sidebar.caption(f"Đang lọc biểu đồ: {len(filtered_df)}/{len(master_df)} lượt SUCCESS")

    if not filtered_df.empty:
        df_detail = pd.DataFrame(
            {
                "Run ID": filtered_df["run_id"],
                "IDE": filtered_df["ide_label"],
                "Task": filtered_df["task_id"],
                "Điều kiện": filtered_df["prompt_condition"],
                "Điểm tổng": filtered_df["weighted_total_score"],
                "HTML Validity": filtered_df["html_validity_score"],
                "Accessibility": filtered_df["accessibility_score"],
                "Responsive": filtered_df["responsive_score"],
                "Design Similarity": filtered_df["design_similarity_score"],
                "Code Quality": filtered_df["code_quality_score"],
                "Runtime Cleanliness": filtered_df["runtime_cleanliness_score"],
                "Thời gian (s)": filtered_df["duration_seconds"],
                "Tổng LOC": filtered_df["total_loc"],
                "Trạng thái": filtered_df["status"],
            }
        )

tab_reports, tab_agreement, tab_overview, tab_boxplot, tab_cond, tab_metrics = st.tabs(
    [
        "1. 4 Bảng Báo Cáo (Mean ± SD)",
        "2. Độ Đồng Thuận (ICC / Kappa)",
        "3. So Sánh 3 IDE",
        "4. Độ Ổn Định (Boxplot)",
        "5. Chữ vs Ảnh",
        "6. 6 Nhóm Tiêu Chí",
    ]
)

# ==================== TAB 1: 4 BẢNG THỐNG KÊ BÁO CÁO KHOA HỌC ====================
with tab_reports:
    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:10px; padding-top:8px; margin-bottom:14px;">
            {get_svg("table", size=22, color="#0B57D0")}
            <span style="font-weight:700; font-size:1.15rem; color:#1F1F1F;">
                4 Bảng Thống Kê Chuẩn Báo Cáo Nghiên Cứu (Mean ± SD, UTF-8-SIG Excel Ready)
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    exp_slug = (exp_param or "all").lower()

    # Bảng 1
    st.subheader("Bảng 1 — Đối sánh tổng hợp 3 công cụ IDE (Cursor vs Windsurf vs VS Code)")
    df_t1 = report_bundle["table1_ide_comparison"]
    st.dataframe(df_t1.drop(columns=["ide_key"], errors="ignore"), use_container_width=True, hide_index=True)
    st.download_button(
        label="Tải Bảng 1 (.CSV cho Excel)",
        data=df_t1.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"table1_ide_comparison_{exp_slug}.csv",
        mime="text/csv",
        icon=":material/download:",
        key="dl_analytics_t1",
    )

    st.divider()

    # Bảng 2
    st.subheader("Bảng 2 — So sánh 2 điều kiện đầu vào (text_only vs text_image) & Chênh lệch Δ")
    df_t2 = report_bundle["table2_condition_comparison"]
    st.dataframe(df_t2.drop(columns=["ide_key"], errors="ignore"), use_container_width=True, hide_index=True)
    st.download_button(
        label="Tải Bảng 2 (.CSV cho Excel)",
        data=df_t2.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"table2_condition_comparison_{exp_slug}.csv",
        mime="text/csv",
        icon=":material/download:",
        key="dl_analytics_t2",
    )

    st.divider()

    # Bảng 3
    st.subheader("Bảng 3 — Phân tích điểm tổng hợp (Mean ± SD) theo 8 bài toán (T01 → T08)")
    df_t3 = report_bundle["table3_task_breakdown"]
    st.dataframe(df_t3, use_container_width=True, hide_index=True)
    st.download_button(
        label="Tải Bảng 3 (.CSV cho Excel)",
        data=df_t3.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"table3_task_breakdown_{exp_slug}.csv",
        mime="text/csv",
        icon=":material/download:",
        key="dl_analytics_t3",
    )

    st.divider()

    # Bảng 4
    st.subheader("Bảng 4 — Tổng hợp đánh giá định tính của con người (giải mã blind_code → IDE)")
    df_t4 = report_bundle["table4_human_ratings"]
    st.dataframe(df_t4.drop(columns=["ide_key"], errors="ignore"), use_container_width=True, hide_index=True)
    col_dl4a, col_dl4b = st.columns(2)
    with col_dl4a:
        st.download_button(
            label="Tải Bảng 4 — Human Ratings (.CSV)",
            data=df_t4.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"table4_human_ratings_{exp_slug}.csv",
            mime="text/csv",
            icon=":material/download:",
            key="dl_analytics_t4",
            use_container_width=True,
        )
    with col_dl4b:
        st.download_button(
            label="Tải Bảng Dữ Liệu Gốc Đầy Đủ (master_dataset.csv)",
            data=master_df.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"master_dataset_{exp_slug}.csv",
            mime="text/csv",
            type="primary",
            icon=":material/download:",
            key="dl_analytics_master",
            use_container_width=True,
        )

# ==================== TAB 2: ĐỘ ĐỒNG THUẬN LIÊN ĐÁNH GIÁ ====================
with tab_agreement:
    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:10px; padding-top:8px; margin-bottom:14px;">
            {get_svg("gavel", size=22, color="#0B57D0")}
            <span style="font-weight:700; font-size:1.15rem; color:#1F1F1F;">
                Độ Tin Cậy Liên Đánh Giá (Inter-Rater Reliability: ICC, Weighted Kappa & Krippendorff's Alpha)
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    irr_status = agreement_stats.get("status", "NO_DATA")
    if irr_status != "SUCCESS":
        m3_banner(
            f"<b>[{irr_status}]</b> {agreement_stats.get('message', 'Chưa đủ dữ liệu để tính độ đồng thuận.')}",
            banner_type="warning",
            icon_name="warning",
        )
    else:
        m3_banner(
            f"<b>{agreement_stats.get('message', '')}</b> — Mức độ đồng thuận tổng thể theo thang Landis & Koch: "
            f"<b>{agreement_stats.get('agreement_level', 'N/A')}</b>.",
            banner_type="success",
            icon_name="check_circle",
        )

    def _fmt_coeff(val):
        return f"{val:.3f}" if isinstance(val, (int, float)) else "N/A"

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        m3_card(
            value=_fmt_coeff(agreement_stats.get("overall_icc")),
            label="ICC(2,1) Tổng thể",
            secondary="Intraclass Correlation",
            badge=agreement_stats.get("agreement_level", "N/A"),
            badge_type="primary",
            icon_name="analytics",
        )
    with c2:
        m3_card(
            value=_fmt_coeff(agreement_stats.get("overall_weighted_kappa")),
            label="Weighted Cohen's Kappa",
            secondary="Quadratic Weighted",
            badge="Kappa",
            badge_type="secondary",
            icon_name="gavel",
        )
    with c3:
        m3_card(
            value=_fmt_coeff(agreement_stats.get("overall_krippendorff_alpha")),
            label="Krippendorff's Alpha",
            secondary="Interval / Multi-rater",
            badge="Alpha",
            badge_type="success",
            icon_name="check_circle",
        )
    with c4:
        m3_card(
            value=f"{agreement_stats.get('exact_agreement_pct', 0.0):.1f}% / {agreement_stats.get('within_one_point_pct', 0.0):.1f}%",
            label="Exact / Within-1 (%)",
            secondary=f"SD giữa người chấm: {agreement_stats.get('inter_rater_std', 0.0):.3f}",
            badge=f"{agreement_stats.get('total_raters', 0)} Raters",
            badge_type="neutral",
            icon_name="task",
        )

    st.markdown("<br>", unsafe_allow_html=True)
    df_agr = report_bundle["table4_inter_rater_agreement"]
    st.dataframe(df_agr, use_container_width=True, hide_index=True)
    st.download_button(
        label="Tải Bảng Độ Đồng Thuận (.CSV cho Excel)",
        data=df_agr.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"table4_inter_rater_agreement_{exp_slug}.csv",
        mime="text/csv",
        icon=":material/download:",
        key="dl_analytics_irr",
    )

# ==================== TAB 3: XẾP HẠNG & BAR CHART ====================
with tab_overview:
    if df_detail.empty:
        m3_banner("Chưa có lượt SUCCESS nào khớp bộ lọc để vẽ biểu đồ.", banner_type="info", icon_name="info")
    else:
        st.markdown(
            f"""
            <div style="display:flex; align-items:center; gap:10px; padding-top:8px; margin-bottom:14px;">
                {get_svg("chart_bar", size=22, color="#0B57D0")}
                <span style="font-weight:700; font-size:1.15rem; color:#1F1F1F;">Tổng Điểm Chuẩn Hóa Theo Lượt Chạy (0 - 100 Điểm)</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        fig_total = px.bar(
            df_detail,
            x="Run ID",
            y="Điểm tổng",
            color="IDE",
            text="Điểm tổng",
            hover_data=["Task", "Điều kiện", "Thời gian (s)", "Tổng LOC"],
            labels={"Điểm tổng": "Điểm chuẩn hóa (/100)"},
            color_discrete_sequence=M3_PALETTE,
        )
        fig_total.update_traces(texttemplate="%{text:.2f}đ", textposition="outside", marker_line_width=0)
        fig_total.update_layout(**m3_plotly_layout(height=380))
        fig_total.update_layout(yaxis=dict(range=[0, 110], gridcolor="#E1E3E1"))
        st.plotly_chart(fig_total, use_container_width=True)

        col_s1, col_s2 = st.columns(2)
        with col_s1:
            ide_group = df_detail.groupby("IDE")["Điểm tổng"].mean().reset_index()
            fig_ide = px.bar(
                ide_group,
                x="IDE",
                y="Điểm tổng",
                color="IDE",
                text="Điểm tổng",
                color_discrete_sequence=M3_PALETTE,
            )
            fig_ide.update_traces(texttemplate="%{text:.2f}đ", textposition="outside")
            fig_ide.update_layout(**m3_plotly_layout(height=350, title="Điểm Trung Bình Theo Từng IDE"))
            fig_ide.update_layout(yaxis=dict(range=[0, 110], gridcolor="#E1E3E1"))
            st.plotly_chart(fig_ide, use_container_width=True)

        with col_s2:
            ide_time = df_detail.groupby("IDE")["Thời gian (s)"].mean().reset_index()
            fig_time = px.bar(
                ide_time,
                x="IDE",
                y="Thời gian (s)",
                color="IDE",
                text="Thời gian (s)",
                color_discrete_sequence=M3_PALETTE,
            )
            fig_time.update_traces(texttemplate="%{text:.1f}s", textposition="outside")
            fig_time.update_layout(**m3_plotly_layout(height=350, title="Thời Gian Sinh Code Trung Bình (Giây)"))
            st.plotly_chart(fig_time, use_container_width=True)

# ==================== TAB 4: BOXPLOT ĐỘ ỔN ĐỊNH ====================
with tab_boxplot:
    if df_detail.empty:
        m3_banner("Chưa có lượt SUCCESS nào khớp bộ lọc để vẽ Boxplot.", banner_type="info", icon_name="info")
    else:
        col_b1, col_b2 = st.columns(2)
        with col_b1:
            fig_box_ide = px.box(
                df_detail,
                x="IDE",
                y="Điểm tổng",
                color="IDE",
                points="all",
                labels={"Điểm tổng": "Điểm tổng (/100)"},
                color_discrete_sequence=M3_PALETTE,
            )
            fig_box_ide.update_layout(**m3_plotly_layout(height=400, title="Phân Bố Điểm Tổng Theo Từng IDE"))
            fig_box_ide.update_layout(yaxis=dict(range=[0, 105], gridcolor="#E1E3E1"))
            st.plotly_chart(fig_box_ide, use_container_width=True)

        with col_b2:
            fig_box_time = px.box(
                df_detail,
                x="IDE",
                y="Thời gian (s)",
                color="IDE",
                points="all",
                labels={"Thời gian (s)": "Thời gian (giây)"},
                color_discrete_sequence=M3_PALETTE,
            )
            fig_box_time.update_layout(**m3_plotly_layout(height=400, title="Phân Bố Thời Gian Thực Thi Theo Từng IDE"))
            st.plotly_chart(fig_box_time, use_container_width=True)

# ==================== TAB 5: ĐIỀU KIỆN TEXT VS IMAGE ====================
with tab_cond:
    if df_detail.empty:
        m3_banner("Chưa có lượt SUCCESS nào khớp bộ lọc.", banner_type="info", icon_name="info")
    else:
        cond_comp = df_detail.groupby(["IDE", "Điều kiện"])[["Điểm tổng", "Design Similarity", "Thời gian (s)"]].mean().reset_index()
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            fig_cond_score = px.bar(
                cond_comp,
                x="IDE",
                y="Điểm tổng",
                color="Điều kiện",
                barmode="group",
                text="Điểm tổng",
                color_discrete_sequence=["#0B57D0", "#984061"],
            )
            fig_cond_score.update_traces(texttemplate="%{text:.1f}đ", textposition="outside")
            fig_cond_score.update_layout(**m3_plotly_layout(height=380, title="Điểm Tổng Hợp: Prompt Chữ vs Prompt + Ảnh"))
            fig_cond_score.update_layout(yaxis=dict(range=[0, 110], gridcolor="#E1E3E1"))
            st.plotly_chart(fig_cond_score, use_container_width=True)

        with col_c2:
            fig_cond_sim = px.bar(
                cond_comp,
                x="IDE",
                y="Design Similarity",
                color="Điều kiện",
                barmode="group",
                text="Design Similarity",
                color_discrete_sequence=["#0B57D0", "#984061"],
            )
            fig_cond_sim.update_traces(texttemplate="%{text:.1f}đ", textposition="outside")
            fig_cond_sim.update_layout(**m3_plotly_layout(height=380, title="Design Similarity: Text vs Text+Image"))
            fig_cond_sim.update_layout(yaxis=dict(range=[0, 110], gridcolor="#E1E3E1"))
            st.plotly_chart(fig_cond_sim, use_container_width=True)

# ==================== TAB 6: 6 TIÊU CHÍ ====================
with tab_metrics:
    if df_detail.empty:
        m3_banner("Chưa có lượt SUCCESS nào khớp bộ lọc.", banner_type="info", icon_name="info")
    else:
        metric_cols = ["HTML Validity", "Accessibility", "Responsive", "Design Similarity", "Code Quality", "Runtime Cleanliness"]
        df_melted = df_detail.melt(
            id_vars=["Run ID", "IDE", "Task", "Điều kiện"],
            value_vars=metric_cols,
            var_name="Tiêu chí",
            value_name="Điểm thành phần",
        )
        fig_metrics = px.bar(
            df_melted,
            x="Tiêu chí",
            y="Điểm thành phần",
            color="IDE",
            barmode="group",
            labels={"Điểm thành phần": "Điểm thô (0 - 100)"},
            color_discrete_sequence=M3_PALETTE,
        )
        fig_metrics.update_layout(**m3_plotly_layout(height=420, title="Điểm Số Trung Bình 6 Tiêu Chí Đo Lường"))
        fig_metrics.update_layout(yaxis=dict(range=[0, 110], gridcolor="#E1E3E1"))
        st.plotly_chart(fig_metrics, use_container_width=True)

st.divider()

if not df_detail.empty:
    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">
            {get_svg("visibility", size=20, color="#0B57D0")}
            <span style="font-weight:700; font-size:1.1rem; color:#1F1F1F;">Bảng Dữ Liệu Chi Tiết Các Lượt Chạy SUCCESS</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.dataframe(df_detail, use_container_width=True, hide_index=True)
