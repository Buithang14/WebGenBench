"""E2E Playwright test verifying FastAPI + built React TypeScript SPA across all routes."""

import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from playwright.sync_api import sync_playwright

from app import create_app


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_e2e_react_spa_all_pages(repo_root: Path) -> None:
    dist_index = repo_root / "frontend" / "dist" / "index.html"
    if not dist_index.is_file():
        pytest.skip("Chưa build frontend/dist/index.html")

    port = _find_free_port()
    app = create_app(base_dir=repo_root, sync_on_startup=True)
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    deadline = time.time() + 10.0
    while not server.started and time.time() < deadline:
        time.sleep(0.1)
    assert server.started, "Uvicorn test server failed to start"

    base_url = f"http://127.0.0.1:{port}"
    console_errors: list[str] = []
    page_errors: list[str] = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda exc: page_errors.append(str(exc)))

            routes_and_expected = [
                ("/", "WebGenBench Control Center"),
                ("/tasks", "Quản Lý Bài Tập & Nạp Prompt"),
                ("/experiments", "Khu Vực Điều Khiển Chạy Thí Nghiệm"),
                ("/inspect", "Khu Vực Soi Chi Tiết Kết Quả"),
                ("/rating", "Phòng Chấm Điểm Ẩn Danh"),
                ("/analytics", "Phân Tích & So Sánh Nghiên Cứu"),
                ("/weights", "Cấu Hình Trọng Số & Hệ Thống"),
                ("/export", "Trung Tâm Xuất Dữ Liệu"),
            ]

            for route, expected_heading in routes_and_expected:
                page.goto(f"{base_url}{route}", wait_until="networkidle", timeout=20000)
                page.wait_for_selector("h1", timeout=10000)
                heading_text = page.locator("h1").first.inner_text()
                assert expected_heading in heading_text, f"Route {route} heading mismatch: {heading_text}"

            page.goto(f"{base_url}/inspect?run=run_001", wait_until="networkidle", timeout=20000)
            page.wait_for_timeout(400)
            assert "run_001" in page.content()

            page.get_by_role("button", name="3. Trình Xem Code").click()
            page.wait_for_timeout(500)
            assert "index.html" in page.content()

            browser.close()
    finally:
        server.should_exit = True
        thread.join(timeout=5.0)

    assert page_errors == [], f"Phát hiện lỗi JS PageError: {page_errors}"
    assert console_errors == [], f"Phát hiện Console Errors: {console_errors}"
