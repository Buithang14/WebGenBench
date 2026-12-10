import sys
import time
from pathlib import Path
from typing import Optional
import click

from config.logger import logger
from config.loader import load_all_configs, load_settings
from experiment.task_loader import load_task, list_available_tasks
from experiment.single_runner import create_ide_adapter

BASE_DIR = Path(__file__).resolve().parent

REQUIRED_DIRECTORIES = [
    "workspace",
    "outputs",
    "logs",
    "tasks",
    "designs",
]

@click.group()
def cli():
    """WebGenBench - Nền tảng đánh giá năng lực sinh giao diện web của các IDE AI."""
    pass


@cli.command(name="check-config")
def check_config():
    """Kiểm tra và xác thực toàn bộ cấu hình, thư mục và môi trường của WebGenBench."""
    logger.info(">>> Bắt đầu quá trình kiểm tra cấu hình hệ thống WebGenBench...")

    # 1. Kiểm tra sự tồn tại của các thư mục cốt lõi
    logger.info("Kiểm tra sự tồn tại của các thư mục quan trọng:")
    all_dirs_exist = True
    for dir_name in REQUIRED_DIRECTORIES:
        dir_path = BASE_DIR / dir_name
        exists = dir_path.is_dir()
        status_text = "[OK] Đã tồn tại" if exists else "[THIẾU] Chưa tồn tại"
        logger.info(f" - Thư mục '{dir_name}/': {status_text}")
        if not exists:
            all_dirs_exist = False

    if not all_dirs_exist:
        logger.error("Một số thư mục bắt buộc bị thiếu. Vui lòng kiểm tra lại!")
        sys.exit(1)

    # 2. Đọc và xác thực cấu hình YAML
    try:
        app_config = load_all_configs()
        logger.info("Xác thực các file cấu hình YAML thành công!")
    except Exception as e:
        logger.error(f"Lỗi khi đọc/xác thực cấu hình: {e}")
        sys.exit(1)

    # 3. In bảng tóm tắt cấu hình 3 IDE
    click.echo("\n" + "=" * 70)
    click.echo("           BẢNG CẤU HÌNH CÁC CÔNG CỤ IDE (AI AGENTS)")
    click.echo("=" * 70)
    header_tools = f"{'Mã công cụ':<12} | {'Tên IDE':<18} | {'Agent':<22} | {'Shortcut':<10}"
    click.echo(header_tools)
    click.echo("-" * 70)
    for tool_key, tool in app_config.tools.tools.items():
        row = f"{tool_key:<12} | {tool.name:<18} | {tool.agent_name:<22} | {tool.shortcut:<10}"
        click.echo(row)
    click.echo("=" * 70)

    # 4. In bảng trọng số 6 tiêu chí chấm điểm
    weights = app_config.scoring.weights
    click.echo("\n" + "=" * 70)
    click.echo("           BẢNG TRỌNG SỐ 6 NHÓM TIÊU CHÍ ĐÁNH GIÁ")
    click.echo("=" * 70)
    header_scoring = f"{'STT':<4} | {'Nhóm tiêu chí':<25} | {'Trọng số':<12} | {'Tỷ lệ':<8}"
    click.echo(header_scoring)
    click.echo("-" * 70)
    
    scoring_items = [
        ("1", "HTML Validity", weights.html_validity),
        ("2", "Accessibility", weights.accessibility),
        ("3", "Responsive Design", weights.responsive),
        ("4", "Design Similarity", weights.design_similarity),
        ("5", "Code Quality", weights.code_quality),
        ("6", "Runtime Cleanliness", weights.runtime_cleanliness),
    ]
    
    total_weight = sum(item[2] for item in scoring_items)
    for idx, name, w in scoring_items:
        click.echo(f"{idx:<4} | {name:<25} | {w:<12.2f} | {w * 100:>5.1f}%")
    click.echo("-" * 70)
    click.echo(f"{'TỔNG':<4} | {'TẤT CẢ TIÊU CHÍ':<25} | {total_weight:<12.2f} | {total_weight * 100:>5.1f}%")
    click.echo("=" * 70)

    # 5. Tóm tắt thông số Timing & Viewports
    click.echo("\n" + "=" * 70)
    click.echo("           THÔNG SỐ THỜI GIAN & ĐỘ RỘNG MÀN HÌNH CHỤP ẢNH")
    click.echo("=" * 70)
    timing = app_config.settings.timing
    click.echo(f" - Timeout tối đa         : {timing.timeout_seconds}s")
    click.echo(f" - Thời gian tĩnh (quiet) : {timing.quiet_period_seconds}s")
    click.echo(f" - Thời gian chờ (cooldown): {timing.cooldown_seconds}s")
    click.echo(f" - Viewports kiểm thử     : {app_config.settings.viewports} (px)")
    click.echo("=" * 70 + "\n")

    logger.success("Hoàn tất kiểm tra: Hệ thống sẵn sàng cho Milestone 2!")


@cli.command(name="show-task")
@click.option("--task-id", "-t", default="T01", help="Mã định danh của bài tập (mặc định: T01)")
def show_task(task_id: str):
    """Hiển thị thông tin chi tiết, yêu cầu và nội dung prompt của một bài tập benchmark."""
    logger.info(f">>> Đang nạp và kiểm tra dữ liệu bài tập benchmark '{task_id}'...")

    try:
        task_data = load_task(task_id)
    except Exception as e:
        logger.error(f"Không thể nạp bài tập '{task_id}': {e}")
        available = list_available_tasks()
        if available:
            logger.info(f"Các bài tập hiện có: {', '.join(available)}")
        sys.exit(1)

    meta = task_data.meta

    click.echo("\n" + "=" * 75)
    click.echo(f"        THÔNG TIN BÀI TẬP BENCHMARK: [{meta.task_id}] {meta.name.upper()}")
    click.echo("=" * 75)
    click.echo(f" - Tiêu đề tiếng Việt     : {meta.title_vi}")
    click.echo(f" - File prompt định nghĩa : {meta.prompt_file}")
    click.echo(f" - Các file kết quả mong đợi : {', '.join(meta.expected_files)}")
    
    # Kích thước ảnh thiết kế
    dim_str = f"{task_data.image_dimensions[0]}x{task_data.image_dimensions[1]} px" if task_data.image_dimensions else "Chưa xác định"
    click.echo(f" - Ảnh thiết kế chuẩn     : {meta.reference_image} [Kích thước: {dim_str}]")

    # Danh sách yêu cầu giao diện (UI)
    click.echo("\n" + "-" * 75)
    click.echo(" [YÊU CẦU GIAO DIỆN (UI)]:")
    for idx, req in enumerate(meta.ui_requirements, 1):
        click.echo(f"   {idx}. {req}")

    # Danh sách yêu cầu kỹ thuật
    click.echo("\n" + "-" * 75)
    click.echo(" [YÊU CẦU KỸ THUẬT]:")
    for idx, req in enumerate(meta.technical_requirements, 1):
        click.echo(f"   {idx}. {req}")

    # Nội dung Prompt chuẩn
    click.echo("\n" + "-" * 75)
    click.echo(" [NỘI DUNG PROMPT CHUẨN SẼ GỬI VÀO CÁC IDE AI AGENTS]:")
    click.echo("-" * 75)
    click.echo(task_data.prompt_text)
    click.echo("=" * 75 + "\n")

    logger.success(f"Xác thực bài tập '{task_id}' thành công! Dữ liệu đầu vào đã sẵn sàng.")


@cli.command(name="list-tasks")
def list_tasks_cli():
    """Liệt kê toàn bộ các bài tập Benchmark đã đăng ký trong CSDL SQLite."""
    from storage.db_manager import DBManager

    db_manager = DBManager()
    tasks = db_manager.list_all_tasks()
    if not tasks:
        db_manager.sync_all_tasks_from_disk()
        tasks = db_manager.list_all_tasks()

    click.echo("\n" + "=" * 85)
    click.echo("           DANH SÁCH BÀI TẬP BENCHMARK TRONG CSDL SQLITE (TASKS REGISTRY)")
    click.echo("=" * 85)
    click.echo(f"{'Mã Task':<9} | {'Tên bài tập':<22} | {'Tiêu đề tiếng Việt':<32} | {'Số Run'}")
    click.echo("-" * 85)
    for t in tasks:
        click.echo(f"{t['task_id']:<9} | {t['name']:<22} | {t['title_vi'] or '':<32} | {t['runs_count']}")
    click.echo("=" * 85 + "\n")


@cli.command(name="test-ide")
@click.option("--ide", "-i", type=click.Choice(["cursor", "windsurf", "vscode"], case_sensitive=False), default="cursor", help="Tên IDE cần kiểm tra (cursor, windsurf, vscode)")
@click.option("--action", "-a", type=click.Choice(["smoke-test", "check-path", "launch", "inspect", "close", "test-prompt"], case_sensitive=False), default="smoke-test", help="Hành động kiểm tra")
@click.option("--condition", "-c", type=click.Choice(["text_only", "text_image"], case_sensitive=False), default="text_only", help="Điều kiện thực nghiệm (text_only hoặc text_image)")
def test_ide(ide: str, action: str, condition: str):
    """Kiểm tra điều khiển GUI Automation cho các công cụ IDE."""
    ide = ide.lower()
    logger.info(f">>> Bắt đầu kiểm tra IDE '{ide}' với hành động '{action}' (điều kiện: {condition})...")

    try:
        adapter = create_ide_adapter(ide)
    except NotImplementedError as e:
        logger.error(str(e))
        sys.exit(1)

    if action == "check-path":
        try:
            exe_path = adapter.resolve_executable_path()
            logger.success(f"Đường dẫn file thực thi {ide.upper()}: {exe_path}")
        except Exception as e:
            logger.error(f"Lỗi kiểm tra đường dẫn {ide}: {e}")
            sys.exit(1)
        return

    workspace_run = BASE_DIR / "workspace" / "current_run"
    log_dir = BASE_DIR / "logs"

    if action in ["smoke-test", "launch", "test-prompt"]:
        # 1. Kiểm tra đường dẫn
        try:
            exe_path = adapter.resolve_executable_path()
            logger.info(f"1. Xác nhận đường dẫn thực thi: {exe_path}")
        except Exception as e:
            logger.error(f"Không tìm thấy file thực thi cho {ide.upper()}: {e}")
            sys.exit(1)

        # 2. Chuẩn bị thư mục workspace/current_run sạch
        adapter.prepare_workspace(workspace_run)
        logger.info(f"2. Đã dọn dẹp thư mục làm việc: {workspace_run}")

        # 3. Mở IDE
        logger.info(f"3. Đang mở {ide.upper()}...")
        if not adapter.launch_ide(workspace_run):
            logger.error(f"Mở {ide.upper()} thất bại!")
            sys.exit(1)

        # 4. Kết nối cửa sổ và focus
        logger.info(f"4. Đang kết nối cửa sổ {ide.upper()} và focus...")
        if not adapter.connect_window(timeout=25):
            logger.error(f"Không thể kết nối tới cửa sổ {ide.upper()}!")
            adapter.close_ide()
            sys.exit(1)

        adapter.focus_and_maximize()

        if action == "smoke-test":
            # 5. Xuất cây UI Automation
            tree_file = log_dir / f"{ide}_ui_tree.txt"
            logger.info(f"5. Đang xuất cây giao diện ra {tree_file.name}...")
            adapter.dump_ui_tree(tree_file, max_depth=4)

            # 6. Chờ 2 giây rồi đóng an toàn
            logger.info("6. Chờ 2 giây trước khi đóng cửa sổ an toàn...")
            time.sleep(2.0)
            adapter.close_ide()
            logger.success(f"Hoàn tất quy trình Smoke Test cho {ide.upper()} thành công!")

        elif action == "test-prompt":
            # 5. Nạp prompt và gửi lệnh
            test_prompt = "Hãy tạo một file hello.html đơn giản có tiêu đề Hello WebGenBench ngay trong thư mục hiện tại."
            image_path = None
            if condition == "text_image":
                image_path = BASE_DIR / "designs" / "T01_reference.png"
                logger.info(f"Đính kèm ảnh thiết kế theo điều kiện text_image: {image_path}")

            logger.info(f"5. Đang nạp prompt vào {ide.upper()} Agent...")
            submit_ok = adapter.submit_prompt(prompt_text=test_prompt, image_path=image_path)
            if not submit_ok:
                logger.error("Submit prompt thất bại!")
                adapter.close_ide()
                sys.exit(1)

            # 6. Chờ 5 giây quan sát rồi đóng IDE
            logger.info("6. Chờ 5 giây trước khi đóng cửa sổ...")
            time.sleep(5.0)
            adapter.close_ide()
            logger.success(f"Hoàn tất kiểm thử nạp prompt cho {ide.upper()} Agent!")

        else:
            logger.info("IDE đã được mở và giữ nguyên theo yêu cầu.")

    elif action == "inspect":
        if not adapter.connect_window(timeout=10):
            logger.error(f"Không tìm thấy cửa sổ {ide.upper()} đang chạy để inspect.")
            sys.exit(1)
        tree_file = log_dir / f"{ide}_ui_tree.txt"
        adapter.dump_ui_tree(tree_file, max_depth=4)
        logger.success(f"Đã xuất cây UI ra: {tree_file}")

    elif action == "close":
        if adapter.connect_window(timeout=5):
            adapter.close_ide()
            logger.success(f"Đã đóng cửa sổ {ide.upper()}.")
        else:
            logger.warning(f"Không tìm thấy cửa sổ {ide.upper()} nào để đóng.")


@cli.command(name="run-once")
@click.option("--ide", "-i", type=click.Choice(["cursor", "windsurf", "vscode"], case_sensitive=False), default="cursor", help="Tên IDE thực hiện benchmark")
@click.option("--task", "-t", default="T01", help="Mã bài tập benchmark (ví dụ: T01)")
@click.option("--condition", "-c", type=click.Choice(["text_only", "text_image"], case_sensitive=False), default="text_only", help="Điều kiện thực nghiệm (text_only hoặc text_image)")
@click.option("--run-id", "-r", default=None, help="Mã định danh lần chạy (tùy chọn, mặc định tự sinh)")
@click.option("--timeout", default=None, type=int, help="Thời gian tối đa chờ sinh code (giây, mặc định đọc từ config/settings.yaml)")
@click.option("--quiet", default=None, type=int, help="Thời gian tĩnh lặng file trước khi xác nhận xong (giây, mặc định đọc từ config/settings.yaml)")
@click.option("--skip-eval", is_flag=True, default=False, help="Bỏ qua bước tự động render Playwright và chấm điểm 6 tiêu chí")
def run_once(ide: str, task: str, condition: str, run_id: Optional[str], timeout: Optional[int], quiet: Optional[int], skip_eval: bool):
    """Chạy trọn vẹn 1 lượt benchmark tự động (IDE -> Render Playwright -> Chấm 6 tiêu chí -> Lưu SQLite)."""
    from experiment.single_runner import execute_single_run
    from rendering.browser_renderer import BrowserRenderer
    from metrics.evaluator import evaluate_run

    settings = load_settings()
    effective_timeout = timeout if timeout is not None else settings.timing.timeout_seconds
    effective_quiet = quiet if quiet is not None else settings.timing.quiet_period_seconds

    logger.info(
        f"Khởi động Single Runner: IDE={ide}, Task={task}, Condition={condition}, "
        f"RunID={run_id}, Timeout={effective_timeout}s, Quiet={effective_quiet}s"
    )
    res = execute_single_run(
        ide_name=ide,
        task_id=task,
        condition=condition,
        run_id=run_id,
        timeout_seconds=effective_timeout,
        quiet_period_seconds=effective_quiet,
    )
    actual_run_id = res.get("run_id")
    if res.get("status") != "SUCCESS":
        logger.error(f"Lượt chạy {actual_run_id} kết thúc với trạng thái: {res.get('status')} ({res.get('error_message')})")
        sys.exit(1)

    logger.success(f"Lượt chạy {actual_run_id} sinh code thành công trong {res.get('duration_seconds')}s!")

    if not skip_eval and actual_run_id:
        logger.info(f">>> Tự động kết xuất Playwright cho [{actual_run_id}]...")
        renderer = BrowserRenderer()
        renderer.render_run(actual_run_id)

        logger.info(f">>> Tự động chấm điểm 6 tiêu chí và đồng bộ SQLite cho [{actual_run_id}]...")
        report = evaluate_run(run_id=actual_run_id, task_id=task)

        click.echo("\n" + "=" * 80)
        click.echo(f"   KẾT QUẢ CHẤM ĐIỂM TỰ ĐỘNG: [{actual_run_id}] ({ide.upper()} | {task} | {condition})")
        click.echo("=" * 80)
        click.echo(f"{'Tiêu chí đánh giá':<26} | {'Điểm':<8} | {'Trọng số':<8} | {'Đóng góp':<10}")
        click.echo("-" * 80)
        metric_titles = {
            "html_validity": "1. HTML Validity",
            "accessibility": "2. Accessibility (a11y)",
            "responsive": "3. Responsive Design",
            "design_similarity": "4. Design Similarity",
            "code_quality": "5. Code Quality",
            "runtime_cleanliness": "6. Runtime Cleanliness",
        }
        for k, info in report["metrics"].items():
            name_vi = metric_titles.get(k, k)
            click.echo(f"{name_vi:<26} | {info['score']:>6.1f}   | {info['weight']:>6.2f}   | {info['weighted_contribution']:>6.2f}đ")
        click.echo("=" * 80)
        click.echo(f"  TỔNG ĐIỂM CHUẨN HÓA (TOTAL WEIGHTED SCORE):  {report['total_score']:.2f} / 100.00")
        click.echo("=" * 80 + "\n")


@cli.command(name="render")
@click.option("--run-id", "-r", required=True, help="Mã định danh lần chạy cần render (ví dụ: run_001)")
def render_cli(run_id: str):
    """Mở project trên Chromium bằng Playwright, bắt lỗi runtime và chụp ảnh 3 viewport."""
    from rendering.browser_renderer import BrowserRenderer

    logger.info(f"Bắt đầu kết xuất trình duyệt cho: [{run_id}]...")
    renderer = BrowserRenderer()
    try:
        report = renderer.render_run(run_id)
        click.echo("\n" + "=" * 70)
        click.echo(f"   KẾT QUẢ RENDER PLAYWRIGHT CHO RUN: {run_id}")
        click.echo("=" * 70)
        click.echo(f" - Entry file HTML     : {report['entry_html']}")
        click.echo(f" - Server URL test     : {report['server_url']}")
        click.echo(f" - Lỗi Console Error   : {len(report['runtime_errors']['console_errors'])}")
        click.echo(f" - Lỗi PageError (JS)  : {len(report['runtime_errors']['page_errors'])}")
        click.echo(f" - Lỗi Request Failed  : {len(report['runtime_errors']['failed_requests'])}")
        click.echo("\n [ẢNH SCREENSHOT ĐÃ CHỤP]:")
        for vp, path in report["screenshots"].items():
            click.echo(f"   * Viewport {vp}px -> {path}")
        click.echo("=" * 70 + "\n")
        logger.success(f"Hoàn thành render và lưu báo cáo tại: outputs/{run_id}/render_report.json")
    except Exception as e:
        logger.error(f"Render thất bại: {e}")
        sys.exit(1)


@cli.command(name="evaluate")
@click.option("--run-id", "-r", required=True, help="Mã định danh lần chạy cần chấm điểm (ví dụ: run_001)")
@click.option("--task", "-t", default=None, help="Mã bài tập (tùy chọn, mặc định lấy từ metadata)")
def evaluate_cli(run_id: str, task: Optional[str]):
    """Chạy toàn bộ bộ máy chấm điểm định lượng 6 tiêu chí cho một Run."""
    from metrics.evaluator import evaluate_run

    logger.info(f"Bắt đầu quy trình chấm điểm tự động cho: [{run_id}]...")
    try:
        report = evaluate_run(run_id=run_id, task_id=task)

        click.echo("\n" + "=" * 80)
        click.echo(f"   BẢNG ĐIỂM ĐÁNH GIÁ ĐỊNH LƯỢNG WEBGENBENCH: [{run_id}] (Task: {report['task_id']})")
        click.echo("=" * 80)
        click.echo(f"{'Tiêu chí đánh giá':<26} | {'Điểm':<8} | {'Trọng số':<8} | {'Đóng góp':<10} | {'Trạng thái'}")
        click.echo("-" * 80)

        metric_titles = {
            "html_validity": "1. HTML Validity",
            "accessibility": "2. Accessibility (a11y)",
            "responsive": "3. Responsive Design",
            "design_similarity": "4. Design Similarity",
            "code_quality": "5. Code Quality",
            "runtime_cleanliness": "6. Runtime Cleanliness",
        }

        for k, info in report["metrics"].items():
            name_vi = metric_titles.get(k, k)
            sc = info["score"]
            w = info["weight"]
            cb = info["weighted_contribution"]
            status = "Xuất sắc" if sc >= 85 else ("Tốt" if sc >= 70 else "Cần cải thiện")
            click.echo(f"{name_vi:<26} | {sc:>6.1f}   | {w:>6.2f}   | {cb:>6.2f}đ    | {status}")

        click.echo("=" * 80)
        click.echo(f"  TỔNG ĐIỂM CHUẨN HÓA (TOTAL WEIGHTED SCORE):  {report['total_score']:.2f} / 100.00")
        click.echo("=" * 80 + "\n")

        # In danh sách cảnh báo nếu có
        issues_found = []
        for k, info in report["metrics"].items():
            for iss in info.get("issues", []):
                issues_found.append(f"[{metric_titles.get(k, k)}] {iss}")

        if issues_found:
            click.echo(" [CÁC VẤN ĐỀ CẦN LƯU Ý]:")
            for iss in issues_found[:8]:
                click.echo(f"   ! {iss}")
            if len(issues_found) > 8:
                click.echo(f"   ... và {len(issues_found) - 8} vấn đề khác (xem chi tiết trong metrics_report.json).")
            click.echo("")

        logger.success(f"Hoàn tất chấm điểm! Báo cáo đầy đủ: outputs/{run_id}/metrics_report.json")

    except Exception as e:
        logger.error(f"Đánh giá thất bại: {e}")
        sys.exit(1)


@cli.command(name="init-db")
def init_db_cli():
    """Khởi tạo CSDL SQLite, đồng bộ toàn bộ Tasks và các Run sẵn có vào CSDL."""
    from storage.db_manager import DBManager

    logger.info(">>> Bắt đầu khởi tạo cơ sở dữ liệu SQLite cho WebGenBench...")
    db_manager = DBManager()
    db_manager.init_db(auto_sync_tasks=True)

    tasks_count = len(db_manager.list_all_tasks())

    outputs_dir = BASE_DIR / "outputs"
    synced_count = 0
    if outputs_dir.exists():
        for run_dir in outputs_dir.iterdir():
            if run_dir.is_dir() and (run_dir / "run_metadata.json").exists():
                run_id = run_dir.name
                try:
                    db_manager.sync_run_from_disk(run_id)
                    synced_count += 1
                except Exception as e:
                    logger.warning(f"Lỗi khi đồng bộ {run_id}: {e}")

    click.echo("\n" + "=" * 70)
    click.echo("        KHỞI TẠO CƠ SỞ DỮ LIỆU SQLITE THÀNH CÔNG")
    click.echo("=" * 70)
    click.echo(f" - Đường dẫn CSDL     : {db_manager.db_path}")
    click.echo(f" - Số Task đã đồng bộ : {tasks_count}")
    click.echo(f" - Số Run đã đồng bộ  : {synced_count}")
    click.echo("=" * 70 + "\n")
    logger.success("Hoàn tất khởi tạo CSDL và đồng bộ dữ liệu vào SQLite!")


@cli.command(name="recalculate-scores")
def recalculate_scores_cli():
    """Tính lại điểm tổng hợp cho toàn bộ các Run trong CSDL theo trọng số mới nhất trong config/scoring.yaml."""
    from storage.db_manager import DBManager
    from scoring.calculator import ScoreCalculator

    logger.info(">>> Đang nạp trọng số mới từ config/scoring.yaml và tính lại điểm số...")
    db_manager = DBManager()
    calculator = ScoreCalculator()
    weights = calculator.load_weights()

    click.echo("\n" + "=" * 70)
    click.echo("     ÁP DỤNG TRỌNG SỐ MỚI TỪ CONFIG/SCORING.YAML")
    click.echo("=" * 70)
    for k, v in weights.items():
        click.echo(f" - {k:<25}: {v:.2f} ({v*100:>5.1f}%)")
    click.echo("=" * 70)

    updated_count = calculator.recalculate_all_scores(db_manager)
    click.echo(f"\n[OK] Đã cập nhật lại điểm tổng hợp cho {updated_count} lượt chạy trong SQLite và file báo cáo.")
    logger.success("Hoàn tất tính lại điểm động thành công!")


@cli.command(name="inspect-run")
@click.option("--run-id", "-r", required=True, help="Mã định danh lần chạy cần truy vết (ví dụ: run_001)")
def inspect_run_cli(run_id: str):
    """Truy vấn từ SQLite và in ra hồ sơ truy vết đầy đủ từ A-Z của run_id."""
    from storage.db_manager import DBManager

    logger.info(f">>> Đang truy vết hồ sơ dữ liệu của [{run_id}] từ CSDL SQLite...")
    db_manager = DBManager()
    try:
        trace = db_manager.get_run_full_trace(run_id)
    except KeyError as e:
        logger.error(str(e))
        sys.exit(1)

    run = trace["run"]
    proj = trace["project"]
    screenshots = trace["screenshots"]
    metrics = trace["automatic_metrics"]
    score = trace["score"]

    click.echo("\n" + "=" * 80)
    click.echo(f"          HỒ SƠ TRUY VẾT THÍ NGHIỆM TỪ SQLITE: [{run_id}]")
    click.echo("=" * 80)
    click.echo(" [THÔNG TIN LƯỢT CHẠY (RUN)]:")
    click.echo(f"  - IDE / Agent           : {run['ide_name'].upper()} / {run['agent_name']}")
    click.echo(f"  - Mã bài tập (Task ID)  : {run['task_id']}")
    click.echo(f"  - Điều kiện thực nghiệm : {run['prompt_condition']}")
    click.echo(f"  - Trạng thái / Thời gian: {run['status']} (thực thi trong {run['duration_seconds']}s)")
    click.echo(f"  - Mã ẩn danh định tính  : {run['blind_code']}")
    click.echo(f"  - Thời điểm bắt đầu     : {run['start_time']}")

    click.echo("\n" + "-" * 80)
    click.echo(" [SẢN PHẨM SINH RA (PROJECT)]:")
    click.echo(f"  - Thư mục lưu trữ       : {proj.get('folder_path')}")
    click.echo(f"  - File HTML chính       : {proj.get('entry_html_file')}")
    click.echo(f"  - Tổng số dòng mã (LOC) : {proj.get('total_lines_of_code')} LOC ({proj.get('file_count')} files)")
    click.echo(f"  - Mã băm SHA-256        : {proj.get('sha256_hash')}")
    click.echo(f"  - Danh sách files       : {', '.join(proj.get('files', []))}")

    click.echo("\n" + "-" * 80)
    click.echo(" [ẢNH CHỤP GIAO DIỆN (SCREENSHOTS & VIEWPORT AUDIT)]:")
    for sc in screenshots:
        audit = sc.get("layout_audit", {})
        layout_issues = audit.get("layout_issues", [])
        overflow_str = "CÓ TRÀN NGANG!" if sc["has_horizontal_overflow"] else "Không tràn"
        click.echo(f"  * Viewport {sc['viewport_width']}px: {overflow_str} | Số lỗi bố cục: {len(layout_issues)}")
        click.echo(f"    Ảnh: {sc['image_path']}")

    click.echo("\n" + "-" * 80)
    click.echo(" [ĐIỂM SỐ 6 TIÊU CHÍ TỰ ĐỘNG (AUTOMATIC METRICS)]:")
    metric_names_vi = {
        "html_validity": "HTML Validity",
        "accessibility": "Accessibility",
        "responsive": "Responsive Design",
        "design_similarity": "Design Similarity",
        "code_quality": "Code Quality",
        "runtime_cleanliness": "Runtime Cleanliness",
    }
    for m_key, m_info in metrics.items():
        name_label = metric_names_vi.get(m_key, m_key)
        issues_cnt = len(m_info.get("issues", []))
        click.echo(f"  * {name_label:<22}: {m_info['raw_score']:>5.1f}/100 ({issues_cnt} cảnh báo)")

    click.echo("\n" + "=" * 80)
    click.echo(f"  TỔNG ĐIỂM CHUẨN HÓA TRONG SQLITE: {score.get('weighted_total_score', 0.0):.2f} / 100.00")
    click.echo(f"  Cập nhật lúc: {score.get('updated_at')}")
    click.echo("=" * 80 + "\n")
    logger.success(f"Truy vết thành công dữ liệu lượt chạy [{run_id}] từ CSDL SQLite!")


@cli.command(name="generate-matrix")
@click.option("--experiment-id", "-e", default="exp_main_144", help="Mã chiến dịch thí nghiệm (mặc định: exp_main_144)")
@click.option("--repetitions", "-n", default=3, type=int, help="Số lần lặp mỗi tổ hợp (mặc định: 3)")
@click.option("--seed", default=42, type=int, help="Seed ngẫu nhiên cố định để gán mã ẩn danh Sample #001..#144")
@click.option("--overwrite", is_flag=True, default=False, help="Ghi đè các lượt thuộc chiến dịch này nếu đã tồn tại")
def generate_matrix_cli(experiment_id: str, repetitions: int, seed: int, overwrite: bool):
    """Sinh ma trận thực nghiệm 144 lượt (3 IDE × 8 Task × 2 Điều kiện × 3 Lặp) kèm mã ẩn danh vào SQLite."""
    from experiment.matrix_generator import generate_experiment_matrix

    logger.info(f">>> Đang sinh ma trận thực nghiệm '{experiment_id}' (repetitions={repetitions}, seed={seed})...")
    try:
        res = generate_experiment_matrix(
            experiment_id=experiment_id,
            repetitions=repetitions,
            seed=seed,
            overwrite=overwrite,
        )
    except Exception as e:
        logger.error(f"Sinh ma trận thất bại: {e}")
        sys.exit(1)

    click.echo("\n" + "=" * 82)
    click.echo(f"      BẢNG TỔNG HỢP MA TRẬN THỰC NGHIỆM: [{res['experiment_id']}] (DB ID: {res['experiment_db_id']})")
    click.echo("=" * 82)
    click.echo(f" - Tổng số lượt trong ma trận : {res['total_planned']} lượt")
    click.echo(f" - Tạo mới vào SQLite         : {res['created_count']} lượt")
    click.echo(f" - Giữ nguyên (đã tồn tại)    : {res['skipped_existing_count']} lượt")
    click.echo(f" - Seed mã ẩn danh (Blind)    : {res['seed']} (ví dụ: {', '.join(res['sample_blind_codes'])})")

    click.echo("\n [PHÂN BỔ THEO IDE]:")
    click.echo(f"   {'IDE':<14} | {'Số lượt':<10}")
    click.echo("   " + "-" * 28)
    for ide_k, cnt in res["breakdown_by_ide"].items():
        click.echo(f"   {ide_k.upper():<14} | {cnt:<10}")

    click.echo("\n [PHÂN BỔ THEO ĐIỀU KIỆN PROMPT]:")
    for cond_k, cnt in res["breakdown_by_condition"].items():
        click.echo(f"   - {cond_k:<14}: {cnt} lượt")

    click.echo("\n [PHÂN BỔ THEO BÀI TẬP (TASKS)]:")
    task_summary = ", ".join(f"{t}: {c}" for t, c in res["breakdown_by_task"].items())
    click.echo(f"   {task_summary}")
    click.echo("=" * 82 + "\n")
    logger.success(f"Hoàn tất sinh ma trận '{experiment_id}' vào SQLite!")


@cli.command(name="batch-status")
@click.option("--experiment-id", "-e", default="exp_main_144", help="Mã chiến dịch cần xem tiến độ (mặc định: exp_main_144)")
@click.option("--ide", "-i", default=None, help="Lọc theo IDE cụ thể (cursor, windsurf, vscode)")
@click.option("--task", "-t", default=None, help="Lọc theo Task cụ thể (ví dụ: T01)")
def batch_status_cli(experiment_id: str, ide: Optional[str], task: Optional[str]):
    """In báo cáo tiến độ chi tiết của chiến dịch 144 lượt theo từng trạng thái và từng IDE."""
    from experiment.batch_runner import BatchExperimentRunner

    runner = BatchExperimentRunner(experiment_id=experiment_id)
    try:
        summary = runner.get_status_summary(ide_filter=ide, task_filter=task)
    except KeyError as e:
        logger.error(str(e))
        sys.exit(1)

    c = summary["counts"]
    click.echo("\n" + "=" * 86)
    click.echo(f"       TIẾN ĐỘ CHIẾN DỊCH THỰC NGHIỆM: [{summary['experiment_id']}] ({summary['experiment_status']})")
    click.echo("=" * 86)
    click.echo(
        f" Tổng số lượt : {summary['total']} | "
        f"SUCCESS: {c['SUCCESS']} | PENDING: {c['PENDING']} | RUNNING: {c['RUNNING']} | "
        f"TIMEOUT: {c['TIMEOUT']} | FAILED: {c['FAILED']} | "
        f"Hoàn thành: {summary['completion_percent']:.1f}%"
    )
    click.echo("-" * 86)
    click.echo(
        f"{'IDE':<12} | {'Tổng':<6} | {'SUCCESS':<8} | {'PENDING':<8} | {'RUNNING':<8} | {'TIMEOUT':<8} | {'FAILED':<7} | {'Tiến độ'}"
    )
    click.echo("-" * 86)
    for ide_name, st_info in summary["by_ide"].items():
        click.echo(
            f"{ide_name.upper():<12} | {st_info['total']:<6} | {st_info['SUCCESS']:<8} | "
            f"{st_info['PENDING']:<8} | {st_info['RUNNING']:<8} | {st_info['TIMEOUT']:<8} | "
            f"{st_info['FAILED']:<7} | {st_info['completion_percent']:>5.1f}%"
        )
    click.echo("=" * 86 + "\n")


@cli.command(name="run-batch")
@click.option("--experiment-id", "-e", default="exp_main_144", help="Mã chiến dịch cần chạy (mặc định: exp_main_144)")
@click.option("--ide", "-i", type=click.Choice(["cursor", "windsurf", "vscode"], case_sensitive=False), default=None, help="Chỉ chạy 1 IDE cụ thể")
@click.option("--task", "-t", default=None, help="Chỉ chạy 1 Task cụ thể (ví dụ: T01)")
@click.option("--limit", "-l", default=None, type=int, help="Giới hạn số lượt chạy tối đa trong phiên (ví dụ: 2 cho Dry-run)")
@click.option("--retry-failed", is_flag=True, default=False, help="Chạy lại cả các lượt FAILED/TIMEOUT trước đó")
@click.option("--resume/--no-resume", default=True, help="Bỏ qua các lượt đã SUCCESS và chạy tiếp từ lượt PENDING")
def run_batch_cli(
    experiment_id: str,
    ide: Optional[str],
    task: Optional[str],
    limit: Optional[int],
    retry_failed: bool,
    resume: bool,
):
    """Thực thi lô thực nghiệm hàng loạt (gom theo IDE, tự chấm điểm, nghỉ cooldown, chống gián đoạn)."""
    from experiment.batch_runner import BatchExperimentRunner

    runner = BatchExperimentRunner(experiment_id=experiment_id)
    try:
        res = runner.run_batch(
            ide_filter=ide,
            task_filter=task,
            limit=limit,
            retry_failed=retry_failed,
        )
    except KeyError as e:
        logger.error(str(e))
        sys.exit(1)

    click.echo("\n" + "=" * 86)
    click.echo(f"          KẾT QUẢ PHIÊN CHẠY HÀNG LOẠT (BATCH): [{experiment_id}]")
    click.echo("=" * 86)
    click.echo(
        f" - Đã xử lý : {res['processed']}/{res['planned_in_batch']} lượt | "
        f"SUCCESS: {res['succeeded']} | TIMEOUT: {res['timeout']} | FAILED: {res['failed']}"
        + (" | [ĐÃ DỪNG AN TOÀN BẰNG CTRL+C]" if res.get("interrupted") else "")
    )
    if res["results"]:
        click.echo("-" * 86)
        click.echo(f"{'Run ID':<42} | {'Blind':<11} | {'Trạng thái':<9} | {'TG (s)':<7} | {'Điểm'}")
        click.echo("-" * 86)
        for row in res["results"]:
            sc_str = f"{row['total_score']:.2f}" if row["total_score"] is not None else "-"
            click.echo(
                f"{row['run_id'][:42]:<42} | {str(row.get('blind_code') or '-'):<11} | "
                f"{row['status']:<9} | {row['duration_seconds']:>6.2f}s | {sc_str}"
            )
    click.echo("=" * 86 + "\n")


@cli.command(name="export-report")
@click.option("--output-dir", "-o", default="outputs/reports", help="Thư mục lưu các tệp báo cáo CSV (mặc định: outputs/reports)")
@click.option("--experiment-id", "-e", default=None, help="Lọc theo tên chiến dịch (ví dụ: exp_main_144). Bỏ trống để lấy toàn bộ lượt SUCCESS trong CSDL.")
def export_report_cli(output_dir: str, experiment_id: Optional[str]):
    """Xuất 4 bảng thống kê báo cáo khoa học (Mean ± SD, Delta, 8 Task, Human Ratings & Độ đồng thuận) cùng master_dataset.csv (UTF-8-SIG)."""
    from scoring.report_stats import export_research_reports

    out_path = Path(output_dir)
    if not out_path.is_absolute():
        out_path = BASE_DIR / out_path

    logger.info(f">>> Đang tổng hợp và xuất báo cáo nghiên cứu (experiment={experiment_id or 'ALL'}) tới: {out_path} ...")
    try:
        res = export_research_reports(output_dir=out_path, experiment_id=experiment_id)
    except Exception as e:
        logger.error(f"Xuất báo cáo nghiên cứu thất bại: {e}")
        sys.exit(1)

    click.echo("\n" + "=" * 86)
    click.echo(f"          XUẤT BÁO CÁO THỐNG KÊ NGHIÊN CỨU WEBGENBENCH (UTF-8-SIG / EXCEL)")
    click.echo("=" * 86)
    click.echo(f" - Phạm vi chiến dịch     : {res['experiment_id']}")
    click.echo(f" - Số lượt SUCCESS nạp vào: {res['success_run_count']} lượt")
    click.echo(f" - Thư mục xuất báo cáo   : {res['output_dir']}")
    click.echo(f" - Độ đồng thuận (IRR)    : [{res['agreement_status']}] {res['agreement_message']}")
    click.echo("-" * 86)
    click.echo(f"{'Bảng dữ liệu':<32} | {'Số dòng':<8} | {'Đường dẫn tệp CSV'}")
    click.echo("-" * 86)
    for key, file_path in res["exported_files"].items():
        rows_cnt = res["row_counts"].get(key, 0)
        click.echo(f"{key:<32} | {rows_cnt:<8} | {file_path}")
    click.echo("=" * 86 + "\n")
    logger.success(f"Đã xuất thành công {len(res['exported_files'])} tệp CSV báo cáo khoa học!")


@cli.command(name="dashboard")
@click.option("--port", "-p", default=8501, type=int, help="Cổng chạy Streamlit Web Server (mặc định: 8501)")
def dashboard_cli(port: int):
    """Khởi động Giao diện Web Dashboard (Streamlit) của WebGenBench trên trình duyệt."""
    import subprocess
    app_path = BASE_DIR / "dashboard" / "app.py"
    logger.info(f">>> Đang khởi động Web Dashboard tại: http://localhost:{port} ...")
    cmd = [sys.executable, "-m", "streamlit", "run", str(app_path), "--server.port", str(port)]
    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        logger.info("Đã dừng Web Dashboard.")


if __name__ == "__main__":
    cli()
