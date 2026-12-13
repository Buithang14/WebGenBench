"""Thin Click CLI commands delegating strictly to services and domain engines."""

import sys
import time
from pathlib import Path
from typing import Optional

import click

from common.config import (
    BACKEND_DIR,
    CONFIGS_DIR,
    LOGS_DIR,
    REPO_ROOT,
    load_all_configs,
    load_settings,
)
from common.database import DatabaseSessionManager
from common.logging import logger
from engines.browser_render import BrowserRenderer
from engines.ide_automation import create_ide_adapter
from modules.benchmark import BatchExperimentRunner, generate_experiment_matrix
from modules.evaluation import EvaluationService
from modules.prompt import PromptService, list_available_tasks, load_task
from modules.report import ReportService
from modules.run import RunService, execute_single_run

REQUIRED_DIRECTORIES = [
    "workspace",
    "outputs",
    "logs",
    "tasks",
    "designs",
    "configs",
]

METRIC_TITLES_VI = {
    "html_validity": "1. HTML Validity",
    "accessibility": "2. Accessibility (a11y)",
    "responsive": "3. Responsive Design",
    "design_similarity": "4. Design Similarity",
    "code_quality": "5. Code Quality",
    "runtime_cleanliness": "6. Runtime Cleanliness",
}


def _create_db_manager() -> DatabaseSessionManager:
    manager = DatabaseSessionManager()
    manager.create_all_tables()
    return manager


@click.group()
def cli() -> None:
    """WebGenBench - Nền tảng đánh giá năng lực sinh giao diện web của các IDE AI."""


@cli.command(name="check-config")
def check_config() -> None:
    """Kiểm tra và xác thực toàn bộ cấu hình, thư mục và môi trường của WebGenBench."""
    logger.info(">>> Bắt đầu quá trình kiểm tra cấu hình hệ thống WebGenBench...")

    all_dirs_exist = True
    for dir_name in REQUIRED_DIRECTORIES:
        dir_path = REPO_ROOT / dir_name
        exists = dir_path.is_dir()
        status_text = "[OK] Đã tồn tại" if exists else "[THIẾU] Chưa tồn tại"
        logger.info(f" - Thư mục '{dir_name}/': {status_text}")
        if not exists:
            all_dirs_exist = False

    if not all_dirs_exist:
        logger.error("Một số thư mục bắt buộc bị thiếu. Vui lòng kiểm tra lại!")
        sys.exit(1)

    try:
        app_config = load_all_configs(config_dir=CONFIGS_DIR)
        logger.info("Xác thực các file cấu hình YAML thành công!")
    except Exception as exc:
        logger.error(f"Lỗi khi đọc/xác thực cấu hình: {exc}")
        sys.exit(1)

    click.echo("\n" + "=" * 70)
    click.echo("           BẢNG CẤU HÌNH CÁC CÔNG CỤ IDE (AI AGENTS)")
    click.echo("=" * 70)
    click.echo(f"{'Mã công cụ':<12} | {'Tên IDE':<18} | {'Agent':<22} | {'Shortcut':<10}")
    click.echo("-" * 70)
    for tool_key, tool in app_config.tools.tools.items():
        click.echo(f"{tool_key:<12} | {tool.name:<18} | {tool.agent_name:<22} | {tool.shortcut:<10}")
    click.echo("=" * 70)

    weights = app_config.scoring.weights
    click.echo("\n" + "=" * 70)
    click.echo("           BẢNG TRỌNG SỐ 6 NHÓM TIÊU CHÍ ĐÁNH GIÁ")
    click.echo("=" * 70)
    click.echo(f"{'STT':<4} | {'Nhóm tiêu chí':<25} | {'Trọng số':<12} | {'Tỷ lệ':<8}")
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

    timing = app_config.settings.timing
    server = app_config.settings.server
    click.echo("\n" + "=" * 70)
    click.echo("           THÔNG SỐ THỜI GIAN, SERVER & VIEWPORTS")
    click.echo("=" * 70)
    click.echo(f" - Timeout tối đa         : {timing.timeout_seconds}s")
    click.echo(f" - Thời gian tĩnh (quiet) : {timing.quiet_period_seconds}s")
    click.echo(f" - Thời gian chờ (cooldown): {timing.cooldown_seconds}s")
    click.echo(f" - Viewports kiểm thử     : {app_config.settings.viewports} (px)")
    click.echo(f" - Server API / Dashboard : {server.host}:{server.api_port} / :{server.dashboard_port}")
    click.echo("=" * 70 + "\n")
    logger.success("Hoàn tất kiểm tra: Hệ thống sẵn sàng!")


@cli.command(name="show-task")
@click.option("--task-id", "-t", default="T01", help="Mã định danh của bài tập (mặc định: T01)")
def show_task(task_id: str) -> None:
    """Hiển thị thông tin chi tiết, yêu cầu và nội dung prompt của một bài tập benchmark."""
    try:
        task_data = load_task(task_id, base_dir=REPO_ROOT)
    except Exception as exc:
        logger.error(f"Không thể nạp bài tập '{task_id}': {exc}")
        available = list_available_tasks(REPO_ROOT / "tasks")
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
    dim_str = (
        f"{task_data.image_dimensions[0]}x{task_data.image_dimensions[1]} px"
        if task_data.image_dimensions
        else "Chưa xác định"
    )
    click.echo(f" - Ảnh thiết kế chuẩn     : {meta.reference_image} [Kích thước: {dim_str}]")

    click.echo("\n" + "-" * 75)
    click.echo(" [YÊU CẦU GIAO DIỆN (UI)]:")
    for idx, req in enumerate(meta.ui_requirements, 1):
        click.echo(f"   {idx}. {req}")

    click.echo("\n" + "-" * 75)
    click.echo(" [YÊU CẦU KỸ THUẬT]:")
    for idx, req in enumerate(meta.technical_requirements, 1):
        click.echo(f"   {idx}. {req}")

    click.echo("\n" + "-" * 75)
    click.echo(" [NỘI DUNG PROMPT CHUẨN SẼ GỬI VÀO CÁC IDE AI AGENTS]:")
    click.echo("-" * 75)
    click.echo(task_data.prompt_text)
    click.echo("=" * 75 + "\n")


@cli.command(name="list-tasks")
def list_tasks_cli() -> None:
    """Liệt kê toàn bộ các bài tập Benchmark từ ổ đĩa & CSDL SQLite."""
    db_manager = _create_db_manager()
    service = PromptService(db_manager=db_manager, base_dir=REPO_ROOT)
    service.sync_all_tasks_from_disk()
    tasks = service.list_tasks()

    click.echo("\n" + "=" * 85)
    click.echo("           DANH SÁCH BÀI TẬP BENCHMARK TRONG CSDL SQLITE (TASKS REGISTRY)")
    click.echo("=" * 85)
    click.echo(f"{'Mã Task':<9} | {'Tên bài tập':<22} | {'Tiêu đề tiếng Việt':<32} | {'Số Run'}")
    click.echo("-" * 85)
    for t in tasks:
        click.echo(f"{t.task_id:<9} | {t.name:<22} | {t.title_vi:<32} | {t.runs_count}")
    click.echo("=" * 85 + "\n")


@cli.command(name="test-ide")
@click.option(
    "--ide",
    "-i",
    type=click.Choice(["cursor", "windsurf", "vscode"], case_sensitive=False),
    default="cursor",
    help="Tên IDE cần kiểm tra",
)
@click.option(
    "--action",
    "-a",
    type=click.Choice(["smoke-test", "check-path", "launch", "inspect", "close", "test-prompt"], case_sensitive=False),
    default="smoke-test",
    help="Hành động kiểm tra",
)
@click.option(
    "--condition",
    "-c",
    type=click.Choice(["text_only", "text_image"], case_sensitive=False),
    default="text_only",
    help="Điều kiện thực nghiệm",
)
def test_ide(ide: str, action: str, condition: str) -> None:
    """Kiểm tra điều khiển GUI Automation cho các công cụ IDE."""
    ide_key = ide.lower()
    try:
        adapter = create_ide_adapter(ide_key)
    except NotImplementedError as exc:
        logger.error(str(exc))
        sys.exit(1)

    if action == "check-path":
        try:
            exe_path = adapter.resolve_executable_path()
            logger.success(f"Đường dẫn file thực thi {ide_key.upper()}: {exe_path}")
        except Exception as exc:
            logger.error(f"Lỗi kiểm tra đường dẫn {ide_key}: {exc}")
            sys.exit(1)
        return

    workspace_run = REPO_ROOT / "workspace" / "current_run"
    if action in ("smoke-test", "launch", "test-prompt"):
        try:
            exe_path = adapter.resolve_executable_path()
            logger.info(f"1. Xác nhận đường dẫn thực thi: {exe_path}")
        except Exception as exc:
            logger.error(f"Không tìm thấy file thực thi cho {ide_key.upper()}: {exc}")
            sys.exit(1)

        adapter.prepare_workspace(workspace_run)
        if not adapter.launch_ide(workspace_run):
            logger.error(f"Mở {ide_key.upper()} thất bại!")
            sys.exit(1)

        if not adapter.connect_window(timeout=25):
            logger.error(f"Không thể kết nối tới cửa sổ {ide_key.upper()}!")
            adapter.close_ide()
            sys.exit(1)

        adapter.focus_and_maximize()
        if action == "smoke-test":
            try:
                adapter.dump_ui_tree(LOGS_DIR / f"{ide_key}_ui_tree.txt", max_depth=4)
                time.sleep(2.0)
            finally:
                adapter.close_ide()
            logger.success(f"Hoàn tất Smoke Test cho {ide_key.upper()}!")
        elif action == "test-prompt":
            test_prompt = "Hãy tạo một file hello.html đơn giản có tiêu đề Hello WebGenBench ngay trong thư mục hiện tại."
            image_path = (REPO_ROOT / "designs" / "T01_reference.png") if condition == "text_image" else None
            try:
                if not adapter.submit_prompt(prompt_text=test_prompt, image_path=image_path):
                    logger.error("Submit prompt thất bại!")
                    sys.exit(1)
                time.sleep(5.0)
            finally:
                adapter.close_ide()
            logger.success(f"Hoàn tất kiểm thử nạp prompt cho {ide_key.upper()} Agent!")
        else:
            logger.info("IDE đã được mở và giữ nguyên theo yêu cầu.")
    elif action == "inspect":
        if not adapter.connect_window(timeout=10):
            logger.error(f"Không tìm thấy cửa sổ {ide_key.upper()} đang chạy.")
            sys.exit(1)
        tree_file = LOGS_DIR / f"{ide_key}_ui_tree.txt"
        adapter.dump_ui_tree(tree_file, max_depth=4)
        logger.success(f"Đã xuất cây UI ra: {tree_file}")
    elif action == "close":
        if adapter.connect_window(timeout=5):
            adapter.close_ide()
            logger.success(f"Đã đóng cửa sổ {ide_key.upper()}.")
        else:
            logger.warning(f"Không tìm thấy cửa sổ {ide_key.upper()} nào để đóng.")


@cli.command(name="run-once")
@click.option("--ide", "-i", type=click.Choice(["cursor", "windsurf", "vscode"], case_sensitive=False), default="cursor")
@click.option("--task", "-t", default="T01")
@click.option("--condition", "-c", type=click.Choice(["text_only", "text_image"], case_sensitive=False), default="text_only")
@click.option("--run-id", "-r", default=None)
@click.option("--timeout", default=None, type=int)
@click.option("--quiet", default=None, type=int)
@click.option("--skip-eval", is_flag=True, default=False)
def run_once(
    ide: str,
    task: str,
    condition: str,
    run_id: Optional[str],
    timeout: Optional[int],
    quiet: Optional[int],
    skip_eval: bool,
) -> None:
    """Chạy trọn vẹn 1 lượt benchmark tự động (IDE -> Render Playwright -> Chấm 6 tiêu chí -> Lưu SQLite)."""
    settings = load_settings(config_dir=CONFIGS_DIR)
    effective_timeout = timeout if timeout is not None else settings.timing.timeout_seconds
    effective_quiet = quiet if quiet is not None else settings.timing.quiet_period_seconds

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
        logger.error(f"Lượt chạy {actual_run_id} kết thúc: {res.get('status')} ({res.get('error_message')})")
        sys.exit(1)

    if not skip_eval and actual_run_id:
        BrowserRenderer(base_outputs_dir=REPO_ROOT / "outputs").render_run(actual_run_id)
        report = EvaluationService(_create_db_manager()).evaluate_run_and_sync(actual_run_id, auto_render=False)

        click.echo("\n" + "=" * 80)
        click.echo(f"   KẾT QUẢ CHẤM ĐIỂM TỰ ĐỘNG: [{actual_run_id}] ({ide.upper()} | {task} | {condition})")
        click.echo("=" * 80)
        click.echo(f"{'Tiêu chí đánh giá':<26} | {'Điểm':<8} | {'Trọng số':<8} | {'Đóng góp':<10}")
        click.echo("-" * 80)
        for k, info in report.metrics.items():
            click.echo(
                f"{METRIC_TITLES_VI.get(k, k):<26} | {info.score:>6.1f}   | {info.weight:>6.2f}   | "
                f"{info.weighted_contribution:>6.2f}đ"
            )
        click.echo("=" * 80)
        click.echo(f"  TỔNG ĐIỂM CHUẨN HÓA (TOTAL WEIGHTED SCORE):  {report.total_score:.2f} / 100.00")
        click.echo("=" * 80 + "\n")


@cli.command(name="render")
@click.option("--run-id", "-r", required=True, help="Mã định danh lần chạy cần render")
def render_cli(run_id: str) -> None:
    """Mở project trên Chromium bằng Playwright, bắt lỗi runtime và chụp ảnh 3 viewport."""
    try:
        report = BrowserRenderer(base_outputs_dir=REPO_ROOT / "outputs").render_run(run_id)
        click.echo("\n" + "=" * 70)
        click.echo(f"   KẾT QUẢ RENDER PLAYWRIGHT CHO RUN: {run_id}")
        click.echo("=" * 70)
        click.echo(f" - Entry file HTML     : {report['entry_html']}")
        click.echo(f" - Server URL test     : {report['server_url']}")
        click.echo(f" - Lỗi Console Error   : {len(report['runtime_errors']['console_errors'])}")
        click.echo(f" - Lỗi PageError (JS)  : {len(report['runtime_errors']['page_errors'])}")
        click.echo(f" - Lỗi Request Failed  : {len(report['runtime_errors']['failed_requests'])}")
        for vp, path in report["screenshots"].items():
            click.echo(f"   * Viewport {vp}px -> {path}")
        click.echo("=" * 70 + "\n")
    except Exception as exc:
        logger.error(f"Render thất bại: {exc}")
        sys.exit(1)


@cli.command(name="evaluate")
@click.option("--run-id", "-r", required=True, help="Mã định danh lần chạy cần chấm điểm")
@click.option("--task", "-t", default=None, help="Mã bài tập (tùy chọn)")
def evaluate_cli(run_id: str, task: Optional[str]) -> None:
    """Chạy toàn bộ bộ máy chấm điểm định lượng 6 tiêu chí cho một Run."""
    try:
        report = EvaluationService(_create_db_manager()).evaluate_run_and_sync(run_id=run_id, auto_render=True)
        click.echo("\n" + "=" * 80)
        click.echo(f"   BẢNG ĐIỂM ĐÁNH GIÁ ĐỊNH LƯỢNG WEBGENBENCH: [{run_id}] (Task: {task or report.task_id})")
        click.echo("=" * 80)
        click.echo(f"{'Tiêu chí đánh giá':<26} | {'Điểm':<8} | {'Trọng số':<8} | {'Đóng góp':<10} | {'Trạng thái'}")
        click.echo("-" * 80)
        for k, info in report.metrics.items():
            sc = info.score
            status = "Xuất sắc" if sc >= 85 else ("Tốt" if sc >= 70 else "Cần cải thiện")
            click.echo(
                f"{METRIC_TITLES_VI.get(k, k):<26} | {sc:>6.1f}   | {info.weight:>6.2f}   | "
                f"{info.weighted_contribution:>6.2f}đ    | {status}"
            )
        click.echo("=" * 80)
        click.echo(f"  TỔNG ĐIỂM CHUẨN HÓA (TOTAL WEIGHTED SCORE):  {report.total_score:.2f} / 100.00")
        click.echo("=" * 80 + "\n")
    except Exception as exc:
        logger.error(f"Đánh giá thất bại: {exc}")
        sys.exit(1)


@cli.command(name="init-db")
def init_db_cli() -> None:
    """Khởi tạo CSDL SQLite, đồng bộ toàn bộ Tasks và các Run sẵn có vào CSDL."""
    db_manager = _create_db_manager()
    prompt_svc = PromptService(db_manager=db_manager, base_dir=REPO_ROOT)
    prompt_svc.sync_all_tasks_from_disk()
    tasks_count = len(prompt_svc.list_tasks())

    run_svc = RunService(db_manager=db_manager, base_dir=REPO_ROOT)
    synced_count = run_svc.sync_missing_outputs(REPO_ROOT / "outputs")

    click.echo("\n" + "=" * 70)
    click.echo("        KHỞI TẠO CƠ SỞ DỮ LIỆU SQLITE THÀNH CÔNG")
    click.echo("=" * 70)
    click.echo(f" - Đường dẫn CSDL     : {db_manager.db_path}")
    click.echo(f" - Số Task đã đồng bộ : {tasks_count}")
    click.echo(f" - Số Run đồng bộ mới : {synced_count}")
    click.echo("=" * 70 + "\n")


@cli.command(name="recalculate-scores")
def recalculate_scores_cli() -> None:
    """Tính lại điểm tổng hợp cho toàn bộ các Run trong CSDL theo trọng số mới nhất."""
    db_manager = _create_db_manager()
    eval_svc = EvaluationService(db_manager=db_manager, base_dir=REPO_ROOT, config_dir=CONFIGS_DIR)
    updated_count = eval_svc.recalculate_scores()
    click.echo(f"\n[OK] Đã cập nhật lại điểm tổng hợp cho {updated_count} lượt chạy trong SQLite và file báo cáo.")


@cli.command(name="inspect-run")
@click.option("--run-id", "-r", required=True, help="Mã định danh lần chạy cần truy vết")
def inspect_run_cli(run_id: str) -> None:
    """Truy vấn từ SQLite và in ra hồ sơ truy vết đầy đủ từ A-Z của run_id."""
    db_manager = _create_db_manager()
    try:
        trace = RunService(db_manager=db_manager, base_dir=REPO_ROOT).get_run_detail(run_id)
    except Exception as exc:
        logger.error(str(exc))
        sys.exit(1)

    run = trace["run"]
    proj = trace["project"]
    screenshots = trace["screenshots"]
    metrics = trace["automatic_metrics"]
    score = trace["score"]

    click.echo("\n" + "=" * 80)
    click.echo(f"          HỒ SƠ TRUY VẾT THÍ NGHIỆM TỪ SQLITE: [{run_id}]")
    click.echo("=" * 80)
    click.echo(f"  - IDE / Agent           : {run['ide_name'].upper()} / {run['agent_name']}")
    click.echo(f"  - Mã bài tập (Task ID)  : {run['task_id']}")
    click.echo(f"  - Điều kiện thực nghiệm : {run['prompt_condition']}")
    click.echo(f"  - Trạng thái / Thời gian: {run['status']} ({run['duration_seconds']}s)")
    click.echo(f"  - Mã ẩn danh định tính  : {run['blind_code']}")
    click.echo(f"  - File HTML / LOC       : {proj.get('entry_html_file')} | {proj.get('total_lines_of_code')} LOC")
    for sc in screenshots:
        overflow_str = "CÓ TRÀN NGANG!" if sc["has_horizontal_overflow"] else "Không tràn"
        click.echo(f"  * Viewport {sc['viewport_width']}px: {overflow_str} -> {sc['image_path']}")
    for m_key, m_info in metrics.items():
        click.echo(f"  * {m_key:<22}: {m_info['raw_score']:>5.1f}/100 ({len(m_info.get('issues', []))} cảnh báo)")
    click.echo(f"  TỔNG ĐIỂM CHUẨN HÓA: {score.get('weighted_total_score', 0.0):.2f} / 100.00")
    click.echo("=" * 80 + "\n")


@cli.command(name="generate-matrix")
@click.option("--experiment-id", "-e", default="exp_main_144")
@click.option("--repetitions", "-n", default=3, type=int)
@click.option("--seed", default=42, type=int)
@click.option("--overwrite", is_flag=True, default=False)
def generate_matrix_cli(experiment_id: str, repetitions: int, seed: int, overwrite: bool) -> None:
    """Sinh ma trận thực nghiệm 144 lượt (3 IDE x 8 Task x 2 Điều kiện x 3 Lặp) vào SQLite."""
    try:
        res = generate_experiment_matrix(
            experiment_id=experiment_id,
            repetitions=repetitions,
            seed=seed,
            overwrite=overwrite,
            db_manager=_create_db_manager(),
        )
    except Exception as exc:
        logger.error(f"Sinh ma trận thất bại: {exc}")
        sys.exit(1)

    click.echo("\n" + "=" * 82)
    click.echo(f"      BẢNG TỔNG HỢP MA TRẬN THỰC NGHIỆM: [{res['experiment_id']}] (DB ID: {res['experiment_db_id']})")
    click.echo("=" * 82)
    click.echo(f" - Tổng số lượt trong ma trận : {res['total_planned']} lượt")
    click.echo(f" - Tạo mới vào SQLite         : {res['created_count']} lượt")
    click.echo(f" - Giữ nguyên (đã tồn tại)    : {res['skipped_existing_count']} lượt")
    click.echo(f" - Seed mã ẩn danh (Blind)    : {res['seed']} (ví dụ: {', '.join(res['sample_blind_codes'])})")
    click.echo("=" * 82 + "\n")


@cli.command(name="batch-status")
@click.option("--experiment-id", "-e", default="exp_main_144")
@click.option("--ide", "-i", default=None)
@click.option("--task", "-t", default=None)
def batch_status_cli(experiment_id: str, ide: Optional[str], task: Optional[str]) -> None:
    """In báo cáo tiến độ chi tiết của chiến dịch 144 lượt theo từng trạng thái và từng IDE."""
    runner = BatchExperimentRunner(experiment_id=experiment_id, db_manager=_create_db_manager())
    try:
        summary = runner.get_status_summary(ide_filter=ide, task_filter=task)
    except KeyError as exc:
        logger.error(str(exc))
        sys.exit(1)

    c = summary["counts"]
    click.echo("\n" + "=" * 86)
    click.echo(f"       TIẾN ĐỘ CHIẾN DỊCH: [{summary['experiment_id']}] ({summary['experiment_status']})")
    click.echo("=" * 86)
    click.echo(
        f" Tổng: {summary['total']} | SUCCESS: {c['SUCCESS']} | PENDING: {c['PENDING']} | "
        f"RUNNING: {c['RUNNING']} | TIMEOUT: {c['TIMEOUT']} | FAILED: {c['FAILED']} | "
        f"Hoàn thành: {summary['completion_percent']:.1f}%"
    )
    click.echo("=" * 86 + "\n")


@cli.command(name="run-batch")
@click.option("--experiment-id", "-e", default="exp_main_144")
@click.option("--ide", "-i", type=click.Choice(["cursor", "windsurf", "vscode"], case_sensitive=False), default=None)
@click.option("--task", "-t", default=None)
@click.option("--limit", "-l", default=None, type=int)
@click.option("--retry-failed", is_flag=True, default=False)
@click.option("--resume/--no-resume", default=True)
def run_batch_cli(
    experiment_id: str,
    ide: Optional[str],
    task: Optional[str],
    limit: Optional[int],
    retry_failed: bool,
    resume: bool,
) -> None:
    """Thực thi lô thực nghiệm hàng loạt (gom theo IDE, tự chấm điểm, nghỉ cooldown)."""
    _ = resume
    runner = BatchExperimentRunner(experiment_id=experiment_id, db_manager=_create_db_manager())
    try:
        res = runner.run_batch(ide_filter=ide, task_filter=task, limit=limit, retry_failed=retry_failed)
    except KeyError as exc:
        logger.error(str(exc))
        sys.exit(1)

    click.echo(
        f"\nBatch [{experiment_id}]: {res['processed']}/{res['planned_in_batch']} | "
        f"SUCCESS={res['succeeded']}, TIMEOUT={res['timeout']}, FAILED={res['failed']}\n"
    )


@cli.command(name="export-report")
@click.option("--output-dir", "-o", default="outputs/reports")
@click.option("--experiment-id", "-e", default=None)
def export_report_cli(output_dir: str, experiment_id: Optional[str]) -> None:
    """Xuất 4 bảng thống kê báo cáo khoa học + master_dataset.csv (UTF-8-SIG)."""
    out_path = Path(output_dir)
    if not out_path.is_absolute():
        out_path = REPO_ROOT / out_path

    service = ReportService(db_manager=_create_db_manager(), base_dir=REPO_ROOT, config_dir=CONFIGS_DIR)
    try:
        res = service.export_reports_to_directory(output_dir=out_path, experiment_id=experiment_id)
    except Exception as exc:
        logger.error(f"Xuất báo cáo nghiên cứu thất bại: {exc}")
        sys.exit(1)

    click.echo("\n" + "=" * 86)
    click.echo("          XUẤT BÁO CÁO THỐNG KÊ NGHIÊN CỨU WEBGENBENCH (UTF-8-SIG)")
    click.echo("=" * 86)
    click.echo(f" - Phạm vi chiến dịch     : {res['experiment_id']}")
    click.echo(f" - Số lượt SUCCESS nạp vào: {res['success_run_count']} lượt")
    click.echo(f" - Thư mục xuất báo cáo   : {res['output_dir']}")
    for key, file_path in res["exported_files"].items():
        click.echo(f" - {key:<30} ({res['row_counts'].get(key, 0)} rows) -> {file_path}")
    click.echo("=" * 86 + "\n")


@cli.command(name="api")
@click.option("--host", default=None, help="Địa chỉ host lắng nghe")
@click.option("--port", "-p", default=None, type=int, help="Cổng chạy FastAPI Server chế độ dev")
@click.option("--reload", is_flag=True, default=False, help="Bật tự động tải lại khi sửa mã nguồn")
def api_cli(host: Optional[str], port: Optional[int], reload: bool) -> None:
    """Khởi động FastAPI Backend Server cho chế độ phát triển cùng Vite dev server."""
    import uvicorn

    settings = load_settings(config_dir=CONFIGS_DIR)
    target_host = host or settings.server.host
    target_port = port if port is not None else settings.server.api_port
    logger.info(f">>> Đang khởi động FastAPI API Server tại: http://{target_host}:{target_port} ...")
    uvicorn.run(
        "app:app",
        host=target_host,
        port=target_port,
        reload=reload,
        app_dir=str(BACKEND_DIR / "src"),
    )


@cli.command(name="dashboard")
@click.option("--host", default=None, help="Địa chỉ host lắng nghe")
@click.option("--port", "-p", default=None, type=int, help="Cổng chạy WebGenBench Web Server")
def dashboard_cli(host: Optional[str], port: Optional[int]) -> None:
    """Khởi động Web Dashboard (FastAPI + React TypeScript SPA) của WebGenBench trên trình duyệt."""
    import uvicorn

    settings = load_settings(config_dir=CONFIGS_DIR)
    target_host = host or settings.server.host
    target_port = port if port is not None else settings.server.dashboard_port
    dist_index = REPO_ROOT / "frontend" / "dist" / "index.html"
    if not dist_index.is_file():
        logger.warning(
            "Chưa tìm thấy bản build React tại frontend/dist/index.html. "
            "Hãy chạy 'cd frontend && npm.cmd run build' để hiển thị giao diện web."
        )

    logger.info(f">>> Đang khởi động WebGenBench Web Dashboard tại: http://{target_host}:{target_port} ...")
    try:
        uvicorn.run(
            "app:app",
            host=target_host,
            port=target_port,
            app_dir=str(BACKEND_DIR / "src"),
        )
    except KeyboardInterrupt:
        logger.info("Đã dừng Web Dashboard.")
