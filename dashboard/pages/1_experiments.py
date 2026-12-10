import streamlit as st
import time
from pathlib import Path
import sys
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiment.task_loader import load_task, list_available_tasks
from config.loader import load_tools
from experiment.single_runner import execute_single_run
from experiment.batch_runner import BatchRunner, BatchExperimentRunner
from experiment.matrix_generator import generate_experiment_matrix
from rendering.browser_renderer import BrowserRenderer
from metrics.evaluator import evaluate_run
from storage.db_manager import DBManager
from dashboard.theme import (
    apply_m3_theme,
    m3_header,
    m3_card,
    m3_elevated_card,
    m3_outlined_card,
    m3_banner,
    m3_chip
)
from dashboard.icons import get_svg

st.set_page_config(
    page_title="Điều Khiển Thí Nghiệm - WebGenBench (M3)",
    page_icon=":material/rocket_launch:",
    layout="wide"
)
apply_m3_theme()

m3_header(
    title="Khu Vực Điều Khiển Chạy Thí Nghiệm",
    icon_name="rocket"
)

db = DBManager()
db.init_db()
batch_runner = BatchRunner(db_manager=db)
tools_config = load_tools()
available_tasks = list_available_tasks()

tab_single, tab_batch = st.tabs([
    "Chế Độ 1 – Chạy Thử 1 Lượt (Single Run)",
    "Chế Độ 2 – Chạy Hàng Loạt 144 Lần (Batch Experiment)"
])

# ==================== CHẾ ĐỘ 1: CHẠY THỬ 1 LƯỢT ====================
with tab_single:
    st.markdown(f"""
    <div style="display:flex; align-items:center; gap:10px; padding-top:10px; margin-top:8px; margin-bottom:18px;">
        {get_svg("play", size=22, color="#0B57D0")}
        <span style="font-weight:700; font-size:1.15rem; color:#1F1F1F;">Thiết Lập Thực Nghiệm Đơn Lẻ</span>
    </div>
    """, unsafe_allow_html=True)

    col_left, col_right = st.columns([1.1, 0.9], gap="large")

    with col_left:
        # 1. Ô chọn Công cụ IDE
        ide_options = list(tools_config.tools.keys())
        selected_ide = st.selectbox(
            "1. Chọn Công cụ IDE (AI Coding Agent):",
            options=ide_options,
            format_func=lambda x: f"{tools_config.tools[x].name} ({tools_config.tools[x].agent_name} - {tools_config.tools[x].fixed_model})",
            help="Hệ thống sẽ tự động khởi chạy IDE này và nạp prompt vào AI Agent."
        )
        
        # 2. Ô chọn Bài tập
        selected_task_id = st.selectbox(
            "2. Chọn Bài tập (T01 → T08):",
            options=available_tasks,
            index=0 if available_tasks else None,
            format_func=lambda x: f"[{x}] {load_task(x).meta.name} - {load_task(x).meta.title_vi}"
        )

        # 3. Ô chọn Điều kiện
        condition = st.radio(
            "3. Chọn Điều kiện thực nghiệm:",
            options=["text_only", "text_image"],
            format_func=lambda x: "Chỉ có chữ (Text-only)" if x == "text_only" else "Chữ + Ảnh thiết kế (Text + Image)",
            help="Text + Image sẽ nạp cả nội dung văn bản và đính kèm ảnh tham chiếu thiết kế vào cửa sổ AI Agent."
        )

        custom_run_id = st.text_input(
            "Mã định danh lần chạy (Run ID - Tùy chọn):",
            placeholder="Để trống để tự động sinh (ví dụ: cursor_T01_text_only_rep1)",
            help="Nếu để trống, hệ thống sẽ tự động sinh mã định danh theo chuẩn NCKH."
        )

        with st.expander("Tham số thời gian chờ & Render"):
            timeout_sec = st.slider("Timeout tối đa chờ sinh code (giây):", min_value=60, max_value=600, value=180, step=30)
            quiet_sec = st.slider("Thời gian tĩnh lặng file trước khi xác nhận (giây):", min_value=5, max_value=30, value=10, step=1)

        # Nhóm 2 nút bấm to rõ ràng theo đúng đặc tả Plan & Giao diện.docx
        btn_col1, btn_col2 = st.columns([1.2, 1.0])
        with btn_col1:
            start_btn = st.button("Bắt đầu Chạy & Chấm điểm", type="primary", icon=":material/play_arrow:", use_container_width=True)
        with btn_col2:
            reeval_btn = st.button("Chấm điểm lại", icon=":material/replay:", use_container_width=True, help="Chạy lại Render Playwright và tính điểm 6 tiêu chí cho code đã sinh ra.")

        # Xử lý nút: Bắt đầu chạy & chấm điểm
        if start_btn:
            if not selected_task_id:
                st.error("Vui lòng chọn bài tập!")
                st.stop()

            run_id_val = custom_run_id.strip() if custom_run_id.strip() else None
            progress_bar = st.progress(0, text="Đang khởi tạo môi trường...")
            status_box = st.empty()

            try:
                progress_bar.progress(20, text=f"Đang khởi chạy {selected_ide.upper()} và nạp prompt vào AI Agent...")
                status_box.info("Đang thực thi GUI Automation trên màn hình desktop. Vui lòng không chạm chuột/bàn phím...")

                res = execute_single_run(
                    ide_name=selected_ide,
                    task_id=selected_task_id,
                    condition=condition,
                    run_id=run_id_val,
                    timeout_seconds=timeout_sec,
                    quiet_period_seconds=quiet_sec,
                )

                actual_run_id = res.get("run_id")

                if res.get("status") != "SUCCESS":
                    progress_bar.progress(100, text="Quá trình sinh code thất bại!")
                    status_box.error(f"Lượt chạy kết thúc với lỗi: {res.get('error_message')}")
                    st.stop()

                progress_bar.progress(60, text="Sinh code thành công! Đang tiến hành kết xuất Playwright...")
                status_box.success(f"AI đã hoàn tất sinh mã trong {res.get('duration_seconds')}s!")

                progress_bar.progress(75, text="Đang kết xuất Chromium và chụp ảnh 3 viewports...")
                renderer = BrowserRenderer()
                render_report = renderer.render_run(actual_run_id)

                progress_bar.progress(90, text="Đang chấm điểm 6 nhóm tiêu chí định lượng...")
                eval_report = evaluate_run(run_id=actual_run_id, task_id=selected_task_id)

                progress_bar.progress(98, text="Đang đồng bộ dữ liệu vào SQLite...")
                db.sync_run_from_disk(actual_run_id)

                progress_bar.progress(100, text="Hoàn tất trọn vẹn toàn bộ quy trình!")
                st.balloons()
                st.success(f"Lượt chạy [{actual_run_id}] đã hoàn thành xuất sắc!")

            except Exception as e:
                progress_bar.progress(100, text="Đã xảy ra lỗi!")
                status_box.error(f"Đã xảy ra lỗi trong quá trình thực thi: {e}")

        # Xử lý nút: Chấm điểm lại (Re-evaluate)
        if reeval_btn:
            target_id = custom_run_id.strip()
            if not target_id:
                # Lấy run_id gần nhất có sẵn của bài tập này
                all_runs = db.list_all_runs()
                matched = [r["run_id"] for r in all_runs if r["task_id"] == selected_task_id and r["ide_name"] == selected_ide]
                if matched:
                    target_id = matched[-1]
                else:
                    st.warning("Vui lòng nhập Run ID cần chấm điểm lại hoặc đảm bảo đã có sẵn lượt chạy trong outputs/.")
                    st.stop()

            st.info(f"Đang tiến hành chấm điểm lại cho: <b>{target_id}</b>...", icon=":material/sync:")
            try:
                renderer = BrowserRenderer()
                renderer.render_run(target_id)
                eval_res = evaluate_run(run_id=target_id, task_id=selected_task_id)
                db.sync_run_from_disk(target_id)
                st.success(f"Đã chấm điểm lại thành công cho [{target_id}]! Điểm mới: {eval_res.get('total_score', 0):.2f}/100")
                st.rerun()
            except Exception as e:
                st.error(f"Lỗi khi chấm điểm lại: {e}")

    with col_right:
        st.markdown(f"""
        <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">
            {get_svg("task", size=20, color="#0B57D0")}
            <span style="font-weight:700; font-size:1.05rem; color:#1F1F1F;">Thông Tin Đề Bài & Ảnh Thiết Kế Mẫu</span>
        </div>
        """, unsafe_allow_html=True)
        
        if selected_task_id:
            try:
                task_data = load_task(selected_task_id)
                meta = task_data.meta
                st.markdown(f"**Bài tập:** `[{meta.task_id}] {meta.name}` - *{meta.title_vi}*")
                ref_img_path = ROOT_DIR / meta.reference_image
                if ref_img_path.exists():
                    st.image(str(ref_img_path), caption=f"Ảnh thiết kế mẫu: {meta.reference_image}", use_container_width=True)
                with st.expander("Xem trước Prompt chuẩn"):
                    st.code(task_data.prompt_text, language="markdown")
            except Exception as e:
                st.error(f"Lỗi nạp bài tập: {e}")

# ==================== CHẾ ĐỘ 2: CHẠY HÀNG LOẠT 144 LẦN ====================
with tab_batch:
    st.markdown(f"""
    <div style="display:flex; align-items:center; gap:10px; padding-top:10px; margin-top:8px; margin-bottom:10px;">
        {get_svg("analytics", size=22, color="#0B57D0")}
        <span style="font-weight:700; font-size:1.15rem; color:#1F1F1F;">Chiến Dịch Thí Nghiệm Ma Trận 144 Runs (Batch Experiment Runner)</span>
    </div>
    """, unsafe_allow_html=True)
    st.caption("Thiết kế ma trận đầy đủ: 3 IDEs (Cursor, Windsurf, VS Code) × 8 Tasks (T01 → T08) × 2 Điều kiện (text_only / text_image) × 3 Lần lặp = 144 Lượt chạy kèm mã ẩn danh Sample #001 → #144")

    # 1. Quản lý danh sách chiến dịch trong bảng experiments
    existing_experiments = BatchExperimentRunner.list_experiments(db_manager=db)
    exp_names = [e["experiment_id"] for e in existing_experiments]
    if "exp_main_144" not in exp_names:
        exp_names.insert(0, "exp_main_144")

    exp_col1, exp_col2, exp_col3 = st.columns([1.4, 0.8, 1.0])
    with exp_col1:
        selected_exp_id = st.selectbox(
            "Chiến dịch thực nghiệm (Experiment ID):",
            options=exp_names,
            index=0,
            key="batch_selected_exp_id",
        )
    with exp_col2:
        gen_reps = st.number_input("Số lần lặp (Reps):", min_value=1, max_value=5, value=3, key="batch_gen_reps")
    with exp_col3:
        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        gen_matrix_btn = st.button(
            "Sinh Ma Trận 144 Lượt",
            icon=":material/grid_on:",
            type="secondary",
            use_container_width=True,
            help="Sinh ma trận vào bảng experiments & runs trong SQLite (idempotent, không ghi đè lượt đã có).",
        )

    if gen_matrix_btn:
        try:
            gen_res = generate_experiment_matrix(
                experiment_id=selected_exp_id,
                repetitions=int(gen_reps),
                seed=42,
                overwrite=False,
                db_manager=db,
            )
            st.success(
                f"Đã đồng bộ ma trận '{selected_exp_id}': tổng {gen_res['total_planned']} lượt "
                f"(tạo mới {gen_res['created_count']}, giữ nguyên {gen_res['skipped_existing_count']})."
            )
            st.rerun()
        except Exception as e:
            st.error(f"Lỗi khi sinh ma trận: {e}")

    # Kiểm tra xem chiến dịch đã tồn tại trong SQLite chưa
    exp_exists = any(e["experiment_id"] == selected_exp_id for e in existing_experiments)
    if not exp_exists:
        m3_banner(
            f"Chiến dịch <b>{selected_exp_id}</b> chưa có trong CSDL SQLite. "
            "Nhấn nút <b>Sinh Ma Trận 144 Lượt</b> ở trên hoặc chạy <code>python main.py generate-matrix --experiment-id exp_main_144</code>.",
            banner_type="info",
            icon_name="info",
        )
    else:
        batch_exec_runner = BatchExperimentRunner(experiment_id=selected_exp_id, db_manager=db)
        exp_summary = batch_exec_runner.get_status_summary()
        counts = exp_summary["counts"]
        total_planned = exp_summary["total"]
        failed_total = counts["FAILED"] + counts["TIMEOUT"]

        # 2. Thẻ thống kê KPI tổng thể
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            m3_card(value=str(total_planned), label="Tổng lượt ma trận", secondary=f"Trạng thái: {exp_summary['experiment_status']}", badge="Matrix", badge_type="primary", icon_name="task")
        with c2:
            m3_card(value=str(counts["SUCCESS"]), label="Hoàn thành (SUCCESS)", secondary=f"{exp_summary['completion_percent']}% tiến độ", badge="Success", badge_type="success", icon_name="check_circle")
        with c3:
            m3_card(value=str(counts["PENDING"] + counts["RUNNING"]), label="Đang chờ / Đang chạy", secondary=f"Pending: {counts['PENDING']} | Running: {counts['RUNNING']}", badge="Pending", badge_type="neutral", icon_name="history")
        with c4:
            m3_card(value=str(failed_total), label="Lỗi / Timeout", secondary=f"Timeout: {counts['TIMEOUT']} | Failed: {counts['FAILED']}", badge="Failed" if failed_total > 0 else "Clean", badge_type="error" if failed_total > 0 else "success", icon_name="error")

        st.markdown("<br>", unsafe_allow_html=True)
        st.progress(
            exp_summary["completion_percent"] / 100.0,
            text=f"Tổng tiến độ chiến dịch [{selected_exp_id}]: {counts['SUCCESS']}/{total_planned} lượt hoàn thành ({exp_summary['completion_percent']}%)"
        )

        # 3. Thanh tiến độ hoàn thành theo từng IDE (Cursor, Windsurf, VS Code)
        st.markdown(f"""
        <div style="display:flex; align-items:center; gap:8px; margin-top:14px; margin-bottom:8px;">
            {get_svg("rocket", size=20, color="#0B57D0")}
            <span style="font-weight:700; font-size:1.05rem; color:#1F1F1F;">Tiến Độ Hoàn Thành Theo Từng IDE</span>
        </div>
        """, unsafe_allow_html=True)

        ide_keys = list(exp_summary["by_ide"].keys())
        if ide_keys:
            ide_cols = st.columns(len(ide_keys))
            for col_i, ide_k in zip(ide_cols, ide_keys):
                st_ide = exp_summary["by_ide"][ide_k]
                ide_display = tools_config.tools[ide_k].name if ide_k in tools_config.tools else ide_k.upper()
                with col_i:
                    st.markdown(f"**{ide_display}** (`{st_ide['SUCCESS']}/{st_ide['total']}` — **{st_ide['completion_percent']}%**)")
                    st.progress(st_ide["completion_percent"] / 100.0)
                    st.caption(
                        f"Pending: {st_ide['PENDING']} | Timeout: {st_ide['TIMEOUT']} | Failed: {st_ide['FAILED']}"
                    )

        st.divider()

        # 4. Bộ lọc & Điều khiển chạy / tiếp tục lô (Run / Resume Batch)
        st.markdown(f"""
        <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">
            {get_svg("play", size=20, color="#0B57D0")}
            <span style="font-weight:700; font-size:1.05rem; color:#1F1F1F;">Điều Khiển Chạy / Tiếp Tục Lô (Run / Resume Batch)</span>
        </div>
        """, unsafe_allow_html=True)

        ctrl_c1, ctrl_c2, ctrl_c3, ctrl_c4 = st.columns([1.0, 1.0, 0.9, 1.1])
        with ctrl_c1:
            run_ide_filter = st.selectbox(
                "Lọc IDE khi chạy:",
                options=["Tất cả"] + list(tools_config.tools.keys()),
                key="batch_run_ide_filter",
            )
        with ctrl_c2:
            run_task_filter = st.selectbox(
                "Lọc Task khi chạy:",
                options=["Tất cả"] + available_tasks,
                key="batch_run_task_filter",
            )
        with ctrl_c3:
            run_limit = st.number_input(
                "Giới hạn số lượt (--limit, 0 = không giới hạn):",
                min_value=0,
                max_value=144,
                value=2,
                key="batch_run_limit",
            )
        with ctrl_c4:
            st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
            retry_failed_chk = st.checkbox("Chạy lại lượt FAILED/TIMEOUT (--retry-failed)", value=False, key="batch_retry_failed_chk")

        eff_ide = None if run_ide_filter == "Tất cả" else run_ide_filter
        eff_task = None if run_task_filter == "Tất cả" else run_task_filter
        eff_limit = int(run_limit) if int(run_limit) > 0 else None

        cli_parts = [f"python main.py run-batch --experiment-id {selected_exp_id}"]
        if eff_ide:
            cli_parts.append(f"--ide {eff_ide}")
        if eff_task:
            cli_parts.append(f"--task {eff_task}")
        if eff_limit:
            cli_parts.append(f"--limit {eff_limit}")
        if retry_failed_chk:
            cli_parts.append("--retry-failed")
        st.code(" ".join(cli_parts), language="bash")

        action_cols = st.columns([1.2, 1.2, 1.0])
        with action_cols[0]:
            run_resume_btn = st.button("Chạy / Tiếp Tục Lô (Run / Resume Batch)", icon=":material/rocket_launch:", type="primary", use_container_width=True)
        with action_cols[1]:
            refresh_batch_btn = st.button("Làm Mới Tiến Độ", icon=":material/refresh:", use_container_width=True)
        with action_cols[2]:
            retry_failed_btn = st.button("Chạy Lại Các Lượt Lỗi", icon=":material/replay:", use_container_width=True)

        if refresh_batch_btn:
            st.rerun()

        if run_resume_btn or retry_failed_btn:
            use_retry = True if retry_failed_btn else retry_failed_chk
            batch_prog = st.progress(0, text="Đang chuẩn bị hàng đợi thực thi...")
            batch_status_box = st.empty()
            batch_status_box.info("Đang chạy GUI Automation hàng loạt trên desktop. Vui lòng không chạm chuột/bàn phím...")

            def _on_batch_progress(done_idx: int, total_in_batch: int, outcome: dict):
                ratio = done_idx / max(total_in_batch, 1)
                batch_prog.progress(
                    ratio,
                    text=f"Đã xử lý {done_idx}/{total_in_batch}: {outcome['run_id']} -> {outcome['status']}"
                )

            try:
                batch_res = batch_exec_runner.run_batch(
                    ide_filter=eff_ide,
                    task_filter=eff_task,
                    limit=eff_limit,
                    retry_failed=use_retry,
                    progress_callback=_on_batch_progress,
                )
                batch_prog.progress(100, text="Hoàn tất phiên chạy lô!")
                batch_status_box.success(
                    f"Hoàn tất phiên chạy: {batch_res['processed']}/{batch_res['planned_in_batch']} lượt "
                    f"(SUCCESS={batch_res['succeeded']}, TIMEOUT={batch_res['timeout']}, FAILED={batch_res['failed']})."
                )
                st.rerun()
            except Exception as e:
                batch_status_box.error(f"Lỗi khi chạy lô: {e}")

        # 5. Bảng chi tiết ma trận 144 lượt kèm bộ lọc trạng thái
        st.markdown(f"""
        <div style="display:flex; align-items:center; gap:8px; margin-top:18px; margin-bottom:8px;">
            {get_svg("table_chart", size=20, color="#0B57D0")}
            <span style="font-weight:700; font-size:1.05rem; color:#1F1F1F;">Chi Tiết Ma Trận {total_planned} Lượt Chạy (Kèm Mã Ẩn Danh)</span>
        </div>
        """, unsafe_allow_html=True)

        tbl_f1, tbl_f2, tbl_f3 = st.columns(3)
        with tbl_f1:
            filter_status_ui = st.multiselect(
                "Lọc trạng thái:",
                options=["PENDING", "RUNNING", "SUCCESS", "TIMEOUT", "FAILED"],
                default=["PENDING", "RUNNING", "SUCCESS", "TIMEOUT", "FAILED"],
                key="batch_tbl_status_filter",
            )
        with tbl_f2:
            filter_ide_ui = st.multiselect(
                "Lọc IDE hiển thị:",
                options=list(tools_config.tools.keys()),
                default=list(tools_config.tools.keys()),
                key="batch_tbl_ide_filter",
            )
        with tbl_f3:
            filter_task_ui = st.multiselect(
                "Lọc Task hiển thị:",
                options=available_tasks,
                default=available_tasks,
                key="batch_tbl_task_filter",
            )

        filtered_rows = [
            row for row in exp_summary["runs"]
            if row["status"] in filter_status_ui
            and row["ide_name"] in filter_ide_ui
            and row["task_id"] in filter_task_ui
        ]
        df_matrix = pd.DataFrame(filtered_rows)
        if not df_matrix.empty:
            col_rename = {
                "run_id": "Mã Lần Chạy",
                "blind_code": "Mã Ẩn Danh",
                "ide_name": "IDE",
                "task_id": "Bài Tập",
                "prompt_condition": "Điều Kiện",
                "repetition_num": "Lần Lặp",
                "status": "Trạng Thái",
                "duration_seconds": "Thời Gian (s)",
                "total_score": "Điểm (/100)",
                "error_message": "Ghi Chú / Lỗi",
            }
            display_cols = [c for c in col_rename.keys() if c in df_matrix.columns]
            st.dataframe(df_matrix[display_cols].rename(columns=col_rename), use_container_width=True, hide_index=True)
        else:
            st.info("Không có lượt chạy nào khớp với bộ lọc hiện tại.")

    # Khung xem Nhật ký hoạt động trực tiếp (Live Log)
    st.markdown(f"""
    <div style="display:flex; align-items:center; justify-content:space-between; margin-top:20px; margin-bottom:8px;">
        <div style="display:flex; align-items:center; gap:8px;">
            {get_svg("code", size=20, color="#0B57D0")}
            <span style="font-weight:700; font-size:1.05rem; color:#1F1F1F;">Nhật Ký Hoạt Động Trực Tiếp (Live Log)</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    log_file = ROOT_DIR / "logs" / "webgenbench.log"
    if not log_file.exists():
        log_candidates = list((ROOT_DIR / "logs").glob("*.log"))
        log_file = log_candidates[0] if log_candidates else None

    if log_file and log_file.exists():
        try:
            log_lines = log_file.read_text(encoding="utf-8", errors="ignore").splitlines()
            recent_logs = "\n".join(log_lines[-40:])
            st.code(recent_logs or "Chưa có log mới ghi nhận...", language="log")
        except Exception as e:
            st.caption(f"Không thể đọc file log: {e}")
    else:
        st.info("Chưa có tệp nhật ký ghi nhận trong logs/. Khi có lượt chạy diễn ra, log sẽ hiển thị tại đây.")
