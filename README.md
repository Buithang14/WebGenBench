# WebGenBench — Hệ Thống Tự Động Hóa & Đánh Giá Giao Diện Web Của Các AI Coding IDE

**WebGenBench** (v2.0.0) là nền tảng nghiên cứu khoa học kiến trúc **Monorepo + Modular Feature-based** chạy native trên Windows (**Python 3.12 + FastAPI** và **React 18 + TypeScript + Vite**). Hệ thống điều khiển trực tiếp giao diện desktop của 3 IDE tích hợp AI Coding Agent (**Cursor**, **Windsurf + Cascade**, **VS Code + GitHub Copilot Agent**), kết xuất sản phẩm web thực tế qua **Playwright Chromium**, chấm điểm tự động 6 nhóm tiêu chí (`OpenCV`, `scikit-image` SSIM, `BeautifulSoup 4`, `NumPy`, `Pandas`), hỗ trợ đánh giá định tính ẩn danh (`Blind Rating + IRR`) và xuất 4 bảng báo cáo khoa học chuẩn khóa luận.

> **Nguyên tắc thực nghiệm cốt lõi**: Không gọi trực tiếp API của LLM để sinh mã nguồn. Toàn bộ quy trình sinh code đều thao tác tự động trên cửa sổ desktop thật của từng IDE thông qua `BaseIDEAdapter`, tuần tự hóa bằng `AutomationLock` (`ThreadPoolExecutor(max_workers=1)`) để tránh xung đột chuột, bàn phím và clipboard.

> **Lưu ý vận hành**: Backend phải chạy **native trên Windows** (không đóng gói phần Desktop GUI Automation vào Linux container vì `pywinauto`, `pywin32`, `ctypes` và `pyperclip` phụ thuộc trực tiếp vào Windows Interactive Desktop Session/UIA).

---

## 1. Mô Hình Thực Nghiệm (144 Lượt Chạy)

Khung thực nghiệm tiêu chuẩn được thiết kế theo ma trận đối chứng toàn phần:

```text
3 IDEs × 8 Tasks × 2 Điều kiện Prompt × 3 Lần lặp = 144 Runs
```

Mỗi lượt chạy được gán mã định danh `run_id` (`{experiment_id}__{ide}__{task_id}__{condition}__r{rep}`) và mã ẩn danh ngẫu nhiên theo seed cố định (`Sample #001`–`Sample #144`, mặc định `seed=42`) phục vụ chấm điểm mù.

### 3 Công cụ IDE / AI Agent (`configs/tools.yaml`)

| Mã IDE | Tên IDE | AI Agent | Model cấu hình | Phím tắt kích hoạt | Ghi chú phiên bản (`configs/tools.yaml`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `cursor` | Cursor | Cursor Agent | `claude-3-5-sonnet-20241022` | `ctrl+i` | IDE Cursor tích hợp Cursor Agent (Composer) |
| `windsurf` | Windsurf | Cascade | `SWE-1.6 Slow` | `ctrl+l` | Windsurf / Devin Desktop `3.12.17` tích hợp Cascade Agent |
| `vscode` | Visual Studio Code | GitHub Copilot Agent | `gpt-4o` | `ctrl+shift+i` | VS Code `1.129.1` với GitHub Copilot Chat Agent |

### 8 Bài tập Benchmark (`tasks/` & `designs/`)

Mỗi bài tập yêu cầu sinh đúng 3 tệp `index.html`, `style.css`, `script.js` thuần (không framework/CDN ngoài) ngay tại thư mục gốc workspace, đi kèm ảnh thiết kế tham chiếu `1440×900` px trong `designs/`:

| Task ID | Thư mục | Tên bài tập | Mô tả tiếng Việt | Ảnh đối chiếu |
| :--- | :--- | :--- | :--- | :--- |
| `T01` | `tasks/T01_login` | Login Form | Giao diện đăng nhập hiện đại | `designs/T01_reference.png` |
| `T02` | `tasks/T02_registration` | Registration Form | Biểu mẫu đăng ký thành viên đa trường | `designs/T02_reference.png` |
| `T03` | `tasks/T03_dashboard` | Analytics Dashboard | Bảng điều khiển phân tích số liệu KPI | `designs/T03_reference.png` |
| `T04` | `tasks/T04_product_grid` | E-commerce Product Grid | Lưới danh sách sản phẩm thương mại điện tử | `designs/T04_reference.png` |
| `T05` | `tasks/T05_pricing_table` | Pricing Table | Bảng giá dịch vụ và so sánh các gói cước | `designs/T05_reference.png` |
| `T06` | `tasks/T06_user_profile` | User Profile & Settings | Hồ sơ người dùng và cài đặt tài khoản | `designs/T06_reference.png` |
| `T07` | `tasks/T07_checkout_wizard` | Multi-step Checkout Wizard | Quy trình đặt hàng và thanh toán đa bước | `designs/T07_reference.png` |
| `T08` | `tasks/T08_landing_hero` | Landing Page Hero Section | Trang đích giới thiệu sản phẩm công nghệ | `designs/T08_reference.png` |

### 2 Điều kiện Prompt
1. `text_only`: Chỉ nạp đặc tả văn bản (`tasks/<task>/prompt.txt`) vào khung chat AI Agent qua clipboard Windows (`CF_UNICODETEXT`).
2. `text_image`: Nạp đặc tả văn bản kèm ảnh thiết kế mẫu (`designs/<task_id>_reference.png`) qua clipboard Windows (`CF_DIB`) vào khung chat của IDE.

---

## 2. Công Nghệ Cốt Lõi (Tech Stack)

| Tầng hệ thống | Công nghệ & Thư viện | Vai trò chính |
| :--- | :--- | :--- |
| **Backend Web & API** | Python 3.12+, `FastAPI`, `Uvicorn`, `Pydantic v2`, `PyYAML`, `Loguru`, `Click` | REST API chuẩn hóa `ApiResponse` / `ErrorResponse`, WebSocket realtime, CLI 16 lệnh, xác thực cấu hình YAML. |
| **Desktop GUI Automation** | `pywinauto`, `PyAutoGUI`, `pywin32`, `pyperclip`, `ctypes`, `Watchdog`, `Pillow` | Khởi chạy IDE thật, điều khiển cửa sổ UIA, dán prompt UTF-8 & ảnh qua OS Clipboard, phát hiện hoàn tất theo biến động file + trạng thái IDE. |
| **Browser Render & Evaluation** | `Playwright` (Chromium), `http.server`, `OpenCV`, `scikit-image` (SSIM), `BeautifulSoup 4`, `html5lib`, `NumPy`, `Pandas`, `tabulate` | Kết xuất 3 viewport (`375px`, `768px`, `1440px`), bắt lỗi runtime JS/mạng, đo tràn ngang/layout DOM, tính 6 tiêu chí định lượng, IRR và xuất báo cáo. |
| **Database** | `SQLAlchemy 2.0`, `SQLite 3` (WAL mode, `foreign_keys=ON`, `busy_timeout=5000`) | Lưu vết 8 bảng quan hệ tại `storage/webgenbench.db`, truy vấn `joinedload` / `selectinload` tránh N+1. |
| **Frontend SPA** | `React 18`, `TypeScript` (strict), `Vite 6`, `Tailwind CSS` (Material Design 3 tokens + self-hosted `Plus Jakarta Sans` / `Roboto Flex`), `React Router v6`, `TanStack React Query v5`, `TanStack React Table v8`, `Plotly.js`, `CodeMirror 6`, `Material Symbols` (`google/material-design-icons` SVG offline) | Dashboard 8 phân hệ, biểu đồ đa chiều, trình so sánh ảnh slider, trình xem mã nguồn đa ngôn ngữ và cập nhật log/job qua WebSocket. |
| **Testing & Lint** | `pytest`, `httpx`, `ESLint` (`no-explicit-any`, `no-console`), `tsc` | 31 ca kiểm thử backend (`unit`, `api`, `e2e` Playwright) và kiểm tra kiểu tĩnh / lint frontend. |

---

## 3. Cấu Trúc Monorepo + Modular Feature-Based

```text
WebGenBench/
├── backend/                          # Python 3.12: FastAPI, Click CLI, Automation & Evaluation Engines
│   ├── pyproject.toml                # Metadata gói webgenbench-backend (v2.0.0) & entrypoint CLI
│   ├── src/
│   │   ├── app.py                    # FastAPI app factory, CORS, /assets/* mounts & SPA fallback
│   │   ├── common/
│   │   │   ├── config/               # loader.py, writer.py (PyYAML + Pydantic v2), paths.py
│   │   │   ├── database/             # session.py (SQLite WAL), models_registry.py (8 bảng)
│   │   │   ├── exceptions/           # WebGenBenchError & global exception handlers
│   │   │   ├── logging/              # Loguru stdout + logs/webgenbench.log
│   │   │   ├── schemas/              # ApiResponse, ErrorResponse, sanitize_for_json, path safety
│   │   │   └── dependencies.py       # FastAPI DI providers
│   │   ├── modules/                  # Package-by-Feature (router, schemas, models, repository, service)
│   │   │   ├── benchmark/            # Chiến dịch, ma trận 144 runs, BatchExperimentRunner, JobManager
│   │   │   ├── evaluation/           # Cấu hình trọng số/hệ thống, Evaluate & Blind Rating
│   │   │   ├── prompt/               # Quản lý Task / Prompt & đồng bộ ổ đĩa <-> SQLite
│   │   │   ├── report/               # Overview KPI, 4 bảng báo cáo khoa học & Export CSV/JSON/MD
│   │   │   ├── run/                  # Run Inspector, đọc mã nguồn project, execute_single_run
│   │   │   └── ws/                   # WebSocket /ws/jobs/{job_id}, /ws/logs & /api/logs/recent
│   │   ├── engines/                  # Độc lập HTTP & CSDL (pure computation / desktop automation)
│   │   │   ├── ide_automation/       # base_adapter, cursor_adapter, windsurf_adapter, vscode_adapter, factory, clipboard_helper, completion_detector
│   │   │   ├── browser_render/       # ThreadingHTTPServer + Playwright Chromium 3 viewports
│   │   │   └── evaluator/            # 6 metric pure functions, scoring, agreement (IRR), report_tables, artifact_collector
│   │   └── cli/
│   │       └── commands.py           # Click CLI mỏng (16 lệnh) điều phối xuống services/engines
│   └── tests/                        # unit/, api/, e2e/ (pytest + FastAPI TestClient + Playwright)
├── frontend/                         # React 18 + TypeScript (strict) + Vite 6 SPA (Material Design 3)
│   ├── .env.example                  # VITE_API_BASE_URL, VITE_WS_BASE_URL (tùy chọn cho split-origin)
│   ├── eslint.config.js              # ESLint strict (@typescript-eslint/no-explicit-any, no-console)
│   ├── tailwind.config.js            # Cấu hình token màu M3 & font Plus Jakarta Sans / Roboto Flex
│   ├── tsconfig.json                 # TypeScript strict mode
│   ├── vite.config.ts                # Proxy /api, /assets, /ws -> :8000 & manualChunks code-splitting
│   └── src/
│       ├── assets/, components/, configs/, constants/, hooks/, lib/, pages/, providers/, routers/, styles/, types/, utils/
│       └── modules/                  # dashboard, prompt_manager, benchmark_run, ide_monitor, comparison, code_viewer, evaluation_config, reports
├── configs/                          # settings.yaml, scoring.yaml, tools.yaml (PyYAML + Pydantic v2)
├── docs/                             # ARCHITECTURE.md, DATABASE_SCHEMA.md, SCORING_CRITERIA.md
├── scripts/                          # Script Windows (.ps1), khởi tạo/kiểm tra DB, inspect IDE UI, sinh ảnh mẫu
├── main.py                           # Compatibility shim điều hướng tới backend/src/cli/commands.py
├── pytest.ini                        # Cấu hình pytest (testpaths = backend/tests, pythonpath = backend/src)
├── requirements.txt                  # Danh sách phụ thuộc Python
├── tasks/, designs/, outputs/, storage/, logs/, workspace/
└── README.md
```

---

## 4. Giao Diện Web Dashboard (8 Phân Hệ) & API

Frontend SPA sử dụng hệ thống thiết kế **Material Design 3** (`frontend/src/styles/md3.css`), bao gồm 8 tuyến giao diện chính:

| Đường dẫn UI | Phân hệ (`frontend/src/modules/`) | Chức năng chính |
| :--- | :--- | :--- |
| `/` | `dashboard` (`DashboardPage`) | Tổng quan KPI, biểu đồ Radar 6 tiêu chí (Plotly) và bảng xếp hạng các lượt chạy. |
| `/tasks` | `prompt_manager` (`PromptManagerPage`) | Xem danh sách `T01`–`T08`, tạo bài tập mới, sửa prompt, cập nhật yêu cầu UI/kỹ thuật và tải ảnh mẫu. |
| `/experiments` | `benchmark_run` + `ide_monitor` | Sinh ma trận 144 lượt, chạy Single Run / Batch Run, theo dõi job & console log realtime qua WebSocket, hủy lô an toàn. |
| `/inspect` | `comparison` + `code_viewer` | Soi chi tiết từng `run_id`: 4 tab (*So sánh ảnh 3 viewport & thanh trượt 1440px*, *Bảng điểm 6 tiêu chí*, *Trình xem CodeMirror 6*, *Lỗi Runtime*). |
| `/rating` | `evaluation_config` (`BlindRatingPage`) | Chấm điểm định tính ẩn danh Likert 1–5 theo `Sample #xxx` (ẩn hoàn toàn IDE/Agent ở cả API lẫn UI) và xem tab độ đồng thuận IRR. |
| `/analytics` | `reports` (`AnalyticsPage`) | Hiển thị 4 bảng thống kê khoa học (`Mean ± SD`), IRR, bộ lọc đa chiều (IDE/Task/Điều kiện) và biểu đồ Plotly so sánh. |
| `/weights` | `evaluation_config` (`ScoringConfigPage`) | Tùy chỉnh trọng số 6 tiêu chí (tự kiểm tổng `= 1.0`, tái tính điểm toàn SQLite), khôi phục mặc định, cấu hình đường dẫn `.exe`, timing và model/agent. |
| `/export` | `reports` (`ExportCenterPage`) | Tải trực tiếp 6 tệp `.csv` (`UTF-8-SIG`), Full Traces `.json` và Báo cáo tổng hợp `.md`. |

### Các nhóm Endpoint Backend chính (`backend/src/app.py`)
- **REST API**: `/api/health`, `/api/overview`, `/api/tasks/*`, `/api/experiments/*`, `/api/jobs/*`, `/api/runs/*`, `/api/rating/*`, `/api/analytics/*`, `/api/config/*`, `/api/export/*`, `/api/logs/recent`.
- **WebSocket**: `/ws/jobs/{job_id}` (tiến độ job realtime), `/ws/logs` (stream nhật ký từ `logs/webgenbench.log`).
- **Tài nguyên tĩnh**: `/assets/designs` -> `designs/`, `/assets/outputs` -> `outputs/`, `/spa-assets` -> `frontend/dist/spa-assets/` (cùng SPA fallback khi chạy chế độ gộp).

---

## 5. Cài Đặt Môi Trường, Cấu Hình & Chạy Ứng Dụng

### Yêu cầu hệ thống
- **Hệ điều hành**: Windows 10 / 11 (giữ phiên desktop đang mở khóa khi chạy GUI Automation hoặc các bài test clipboard).
- **Runtime**: Python `>= 3.12`, Node.js & npm.
- **Phần mềm IDE**: Cursor, Windsurf (hoặc Devin Desktop) và Visual Studio Code đã đăng nhập sẵn AI Agent tương ứng.

### Bước 1: Khởi tạo môi trường Python & Frontend
```powershell
cd d:\WebGenBench

# 1. Tạo hoặc kích hoạt môi trường ảo .venv (nếu chưa có)
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# Hoặc cài theo chế độ editable package (có sẵn lệnh `webgenbench` và pytest):
# .\.venv\Scripts\python.exe -m pip install -e .\backend[dev]

# 2. Cài đặt trình duyệt Chromium cho Playwright
.\.venv\Scripts\python.exe -m playwright install chromium

# 3. Cài đặt & build Frontend (React 18 + TypeScript + Vite)
cd frontend
npm.cmd install
npm.cmd run build
cd ..
```

### Bước 2: Kiểm tra cấu hình & Khởi tạo CSDL
Trước khi chạy thực nghiệm thật, kiểm tra đường dẫn file thực thi IDE (`executables.cursor`, `executables.windsurf`, `executables.vscode`), tham số `timing` (`timeout_seconds: 180`, `quiet_period_seconds: 10`, `cooldown_seconds: 10`), `viewports` (`[375, 768, 1440]`) và `server` (`127.0.0.1`, API `:8000`, Dashboard `:8501`) trong [configs/settings.yaml](configs/settings.yaml).

> **Biến môi trường tùy chọn**:
> - Backend: `WEBGENBENCH_ROOT` (ghi đè thư mục gốc repo), `WEBGENBENCH_CORS_ORIGINS` (danh sách origin bổ sung, phân tách bằng dấu phẩy).
> - Frontend (`frontend/.env`, tham khảo [frontend/.env.example](frontend/.env.example)): `VITE_API_BASE_URL`, `VITE_WS_BASE_URL` (để trống khi dùng Vite dev proxy hoặc chạy gộp cùng origin).

```powershell
# Xác thực YAML (configs/*.yaml) bằng Pydantic v2 & kiểm tra thư mục bắt buộc
.\.venv\Scripts\python.exe main.py check-config

# Khởi tạo SQLite WAL (8 bảng tại storage/webgenbench.db) và đồng bộ tasks/ & outputs/
.\.venv\Scripts\python.exe main.py init-db
```

### Bước 3: Khởi động ứng dụng trên Windows
- **Chế độ Production gộp (FastAPI phục vụ `frontend/dist` tại `http://127.0.0.1:8501`)**:
  ```powershell
  .\scripts\run_prod.ps1
  # Hoặc chạy trực tiếp:
  .\.venv\Scripts\python.exe main.py dashboard
  ```
- **Chế độ Phát triển (Dev: FastAPI `:8000 --reload` + Vite HMR `:5173` proxy `/api`, `/assets`, `/ws`)**:
  ```powershell
  .\scripts\run_dev.ps1
  ```

---

## 6. Danh Mục Lệnh CLI (`python main.py`) & Scripts Tiện Ích

### Tất cả 16 lệnh Click CLI (`backend/src/cli/commands.py`)

| Nhóm | Lệnh | Chức năng & Tùy chọn chính | Ví dụ |
| :--- | :--- | :--- | :--- |
| **Cấu hình & DB** | `check-config` | Xác thực `configs/*.yaml` bằng Pydantic v2 & kiểm tra thư mục | `.\.venv\Scripts\python.exe main.py check-config` |
| | `init-db` | Khởi tạo CSDL SQLite (WAL + FK) và đồng bộ `tasks/` & `outputs/` | `.\.venv\Scripts\python.exe main.py init-db` |
| **Bài tập** | `list-tasks` | Liệt kê toàn bộ bài tập Benchmark từ ổ đĩa & SQLite | `.\.venv\Scripts\python.exe main.py list-tasks` |
| | `show-task` | Xem chi tiết yêu cầu UI, kỹ thuật và prompt (`-t/--task-id`) | `.\.venv\Scripts\python.exe main.py show-task -t T01` |
| **Kiểm thử IDE** | `test-ide` | Kiểm tra IDE (`-i cursor\|windsurf\|vscode`, `-a smoke-test\|check-path\|launch\|inspect\|close\|test-prompt`, `-c text_only\|text_image`) | `.\.venv\Scripts\python.exe main.py test-ide -i vscode -a smoke-test` |
| **Thực thi Run** | `run-once` | Chạy trọn vẹn 1 lượt (`-i`, `-t`, `-c`, `-r/--run-id`, `--timeout`, `--quiet`, `--skip-eval`) | `.\.venv\Scripts\python.exe main.py run-once -i cursor -t T01 -c text_only` |
| | `generate-matrix` | Sinh ma trận 144 lượt `PENDING` kèm mã ẩn danh (`-e`, `-n/--repetitions`, `--seed`, `--overwrite`) | `.\.venv\Scripts\python.exe main.py generate-matrix` |
| | `batch-status` | In tiến độ chiến dịch theo trạng thái & từng IDE (`-e`, `-i`, `-t`) | `.\.venv\Scripts\python.exe main.py batch-status -e exp_main_144` |
| | `run-batch` | Thực thi hàng loạt gom theo IDE (`-e`, `-i`, `-t`, `-l/--limit`, `--retry-failed`, `--resume/--no-resume`) | `.\.venv\Scripts\python.exe main.py run-batch -i vscode -l 2` |
| **Kết xuất & Điểm** | `render` | Kết xuất Playwright 3 viewports, bắt lỗi console/JS/network (`-r/--run-id`) | `.\.venv\Scripts\python.exe main.py render -r run_001` |
| | `evaluate` | Chạy bộ máy chấm điểm 6 tiêu chí và đồng bộ SQLite (`-r/--run-id`, `-t/--task`) | `.\.venv\Scripts\python.exe main.py evaluate -r run_001` |
| | `recalculate-scores` | Tính lại điểm tổng hợp toàn bộ SQLite & JSON khi đổi `configs/scoring.yaml` | `.\.venv\Scripts\python.exe main.py recalculate-scores` |
| | `inspect-run` | Truy vấn SQLite in hồ sơ truy vết đầy đủ của 1 lượt chạy (`-r/--run-id`) | `.\.venv\Scripts\python.exe main.py inspect-run -r run_001` |
| **Báo cáo & Web** | `export-report` | Xuất 4 bảng báo cáo khoa học (6 CSV `UTF-8-SIG`) (`-o/--output-dir`, `-e/--experiment-id`) | `.\.venv\Scripts\python.exe main.py export-report -o outputs/reports` |
| | `api` | Khởi động FastAPI Dev Server (`--host`, `-p/--port`, `--reload`) | `.\.venv\Scripts\python.exe main.py api --reload` |
| | `dashboard` | Khởi động Web Server gộp phục vụ SPA + API (`--host`, `-p/--port`) | `.\.venv\Scripts\python.exe main.py dashboard` |

### Scripts tiện ích trong `scripts/`

| Script | Công dụng |
| :--- | :--- |
| `scripts/run_dev.ps1` | Mở đồng thời FastAPI Dev Server (`:8000 --reload`) và Vite Dev Server (`:5173`). |
| `scripts/run_prod.ps1` | Chạy `tsc --noEmit`, `vite build` rồi khởi động server production tại `:8501`. |
| `scripts/init_db.py` | Khởi tạo CSDL SQLite 8 bảng và đồng bộ `tasks/` + `outputs/`. |
| `scripts/inspect_db.py` | Kiểm tra nhanh danh sách bảng và số dòng dữ liệu trong `storage/webgenbench.db`. |
| `scripts/read_all_tasks.py` | Quét và hiển thị thông tin các bài tập trong `tasks/`. |
| `scripts/inspect_ide_controls.py` | In cây control UI Automation (UIA) của cửa sổ Cursor / Windsurf / VS Code đang mở. |
| `scripts/search_ide_button.py` | Dò chuỗi giao diện trong gói Electron của Cursor để hỗ trợ xác định selector. |
| `scripts/generate_all_reference_designs.py` | Sinh bộ 8 ảnh thiết kế mẫu chuẩn `1440×900` px (`designs/T01_reference.png`–`T08_reference.png`) bằng Playwright. |

---

## 7. Bộ Chấm Điểm, CSDL SQLite & Báo Cáo Khoa Học

### 6 Nhóm tiêu chí định lượng (`0–100` điểm)
Toàn bộ logic chấm điểm đặt tại `backend/src/engines/evaluator/` dưới dạng **pure functions** với trọng số mặc định trong [configs/scoring.yaml](configs/scoring.yaml) (tổng trọng số bắt buộc bằng `1.0`):

| Mã tiêu chí | Trọng số mặc định | Cơ sở đo lường |
| :--- | :--- | :--- |
| `html_validity` | `0.15` (15%) | Kiểm tra `DOCTYPE`, `lang`, `meta charset/viewport`, `<title>`, trùng lặp `id`, thẻ ngữ nghĩa HTML5 (`main`, `section`, `header`, `form`, `nav`...). |
| `accessibility` | `0.20` (20%) | Kiểm tra nhãn `<label>`/`aria-label` cho input, `alt` cho `<img>`, nhãn nút, thẻ `<h1>`, thuộc tính ARIA/form và lỗi tương phản/kích thước vùng bấm từ DOM audit. |
| `responsive` | `0.20` (20%) | Phân tích `@media`, Flexbox/Grid trong CSS kết hợp đo tràn ngang (`scrollWidth > clientWidth`) và lỗi bố cục DOM trên 3 viewport (`375px`, `768px`, `1440px`). |
| `design_similarity` | `0.25` (25%) | Đối sánh ảnh chụp `1440px` với `designs/{task_id}_reference.png` bằng `OpenCV` + `SSIM` (toàn khung + vùng Card ROI, Color Histogram, tỷ lệ khung hình và mật độ biên Canny). |
| `code_quality` | `0.10` (10%) | Tách biệt 3 tệp `index.html`/`style.css`/`script.js`, hạn chế inline style/event, dùng biến CSS (`--var`), `addEventListener`, kiểm tra nhất quán trạng thái ẩn/hiện. |
| `runtime_cleanliness` | `0.10` (10%) | Trừ điểm dựa trên `pageerror`, `console.error`, `requestfailed` và `console.warning` thu thập từ Playwright Chromium. |

### Đánh giá định tính ẩn danh & Độ đồng thuận (Blind Rating + IRR)
- Người chấm đánh giá theo thang Likert `1..5` cho 4 tiêu chí: **Layout**, **Aesthetics**, **Readability**, **Completeness** thông qua `blind_code` (`Sample #001`–`#144`); các endpoint `/api/rating/*` tuyệt đối không trả ra `run_id`, `ide_name`, `agent_name`, `model_name` hay `prompt_condition`.
- Độ đồng thuận liên đánh giá (`engines/evaluator/agreement.py`) tính toán **ICC(2,1)**, **Weighted Cohen's Kappa** (quadratic), **Krippendorff's Alpha** (interval), tỷ lệ đồng thuận tuyệt đối / lệch tối đa 1 điểm và phân loại theo thang **Landis & Koch**.

### 4 Bảng báo cáo khoa học & CSDL 8 bảng
- Khi chạy `export-report` hoặc tải từ trang `/export`, hệ thống tổng hợp các lượt `SUCCESS` thành 6 tệp `.csv` mã hóa `UTF-8-SIG` (mở trực tiếp trên Microsoft Excel):
  1. `table1_ide_comparison.csv` — Đối sánh 3 IDE (`Mean ± SD`, `Median`, `Min`, `Max`, `N`).
  2. `table2_condition_comparison.csv` — So sánh `text_only` vs `text_image` kèm chênh lệch `Δ`.
  3. `table3_task_breakdown.csv` — Phân tích theo 8 bài toán (`T01`–`T08`).
  4. `table4_human_ratings.csv` — Điểm định tính theo IDE.
  5. `table4_inter_rater_agreement.csv` — Bảng chỉ số đồng thuận IRR.
  6. `master_dataset.csv` — Dữ liệu gốc phẳng sẵn sàng cho Excel / SPSS / R / Python.
- Ngoài ra API `/api/export/json` và `/api/export/markdown` hỗ trợ xuất toàn bộ truy vết JSON và báo cáo Markdown tổng hợp.
- CSDL SQLite (`storage/webgenbench.db`, chế độ WAL) gồm 8 bảng: `experiments`, `tasks`, `runs`, `generated_projects`, `screenshots`, `automatic_metrics`, `scores`, `human_ratings`.

Xem chi tiết tại [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md) và [docs/SCORING_CRITERIA.md](docs/SCORING_CRITERIA.md).

---

## 8. Kiểm Thử & Kiểm Tra Chất Lượng Mã Nguồn

```powershell
# Backend: Unit tests + FastAPI API integration tests + Playwright SPA E2E (31 ca kiểm thử)
.\.venv\Scripts\python.exe -m pytest -v

# Frontend: TypeScript strict check + ESLint (no explicit any, no console) + Vite Production Build
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit
npm.cmd run lint
npm.cmd run build
```

> **Lưu ý khi chạy test**: Giữ màn hình Windows đang mở khóa để các bài kiểm thử clipboard (`test_ide_adapters.py`) truy cập được OS Clipboard, và đảm bảo đã chạy `npm.cmd run build` trong `frontend/` để `test_e2e_react_spa_all_pages` kiểm thử đầy đủ cả 8 trang SPA thay vì bị `skip`.
