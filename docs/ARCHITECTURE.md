# Kiến Trúc Tổng Thể WebGenBench (Monorepo + Modular Feature-based)

WebGenBench là nền tảng tự động hóa thao tác trên các AI IDE desktop (**Cursor**, **Windsurf**, **Visual Studio Code**) trên Windows, kết xuất giao diện web thực tế bằng **Playwright (Chromium)**, đánh giá định lượng 6 nhóm tiêu chí và chấm điểm định tính ẩn danh (Blind Human Evaluation).

## 1. Cấu trúc Monorepo

```text
WebGenBench/
├── backend/                 # Python 3.12: FastAPI, Click CLI, Automation & Evaluation Engines
│   ├── pyproject.toml
│   ├── src/
│   │   ├── app.py           # FastAPI application factory, static mounts & SPA fallback
│   │   ├── common/          # Config loader/writer (PyYAML + Pydantic v2), DB WAL, Exceptions, Loguru, Schemas
│   │   ├── modules/         # Package-by-Feature (prompt, run, evaluation, benchmark, report, ws)
│   │   ├── engines/         # Thuần túy & độc lập HTTP: ide_automation, browser_render, evaluator
│   │   └── cli/             # Click CLI mỏng gọi xuống service/engines
│   └── tests/               # unit/, api/, e2e/ (pytest + Playwright)
├── frontend/                # React 18 + TypeScript (strict) + Vite SPA (Material Design 3)
├── configs/                 # Cấu hình YAML: settings.yaml, scoring.yaml, tools.yaml
├── docs/                    # Kiến trúc hệ thống, lược đồ DB 8 bảng, tiêu chí chấm điểm
├── scripts/                 # Script Windows phát triển local, khởi tạo DB, inspect IDE UI
├── main.py                  # Compatibility shim điều hướng tới backend/src/cli/commands.py
├── tasks/, designs/, outputs/, storage/, logs/, workspace/   # Dữ liệu thực nghiệm & runtime
```

## 2. Nguyên Tắc Phân Tầng Backend

- **Routes (`router.py`) & CLI (`cli/commands.py`)**: Mỏng, không chứa business logic và không truy vấn SQLAlchemy trực tiếp; validate đầu vào bằng Pydantic v2 / Click rồi gọi xuống `service.py` hoặc `engines/`.
- **Feature Modules (`backend/src/modules/`)**: Tổ chức theo nghiệp vụ (`prompt`, `run`, `evaluation`, `benchmark`, `report`, `ws`). Mỗi module tách riêng `router.py`, `schemas.py`, `models.py`, `repository.py` (sử dụng `selectinload`/`joinedload` tránh N+1 query) và `service.py`.
- **Engines (`backend/src/engines/`)**: Độc lập với FastAPI/HTTP:
  - `ide_automation`: Điều khiển desktop native trên Windows (`pywinauto`, `PyAutoGUI`, `pywin32`, `ctypes`, `Watchdog`, `Pillow`). Không chạy được trong Linux container vì phụ thuộc Windows Desktop Session/UIA.
  - `browser_render`: Dựng `http.server` tạm + Playwright Chromium headless chụp 3 viewport (`375px`, `768px`, `1440px`), có `try...finally` đóng browser và server.
  - `evaluator`: Pure computation (`OpenCV`, `scikit-image` SSIM, `BeautifulSoup 4`, `NumPy`, `Pandas`) nhận dữ liệu/đường dẫn và trả về Pydantic model/dict sạch.
- **Event Loop & Concurrency**:
  - `JobManager` dùng `threading.Lock` (`AutomationLock`) và `ThreadPoolExecutor(max_workers=1)` bảo đảm không xung đột chuột/bàn phím/clipboard trên Windows Desktop.
  - Hỗ trợ dừng khẩn cấp (`stop_event` / `POST /api/jobs/{job_id}/cancel`) và đẩy tiến độ realtime qua WebSocket (`/ws/jobs/{job_id}`, `/ws/logs`).
- **Response & Error Envelopes**:
  - Thành công: `{"success": true, "data": ..., "message": ...}`.
  - Lỗi chuẩn hóa (`WebGenBenchError`, `HTTPException`, `RequestValidationError`): `{"success": false, "error": {"code": ..., "message": ..., "detail": ...}}`.
