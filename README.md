# WebGenBench

**WebGenBench** (`v2.0.0`) là nền tảng nghiên cứu khoa học chạy native trên Windows dùng để **tự động hóa, đo lường và đánh giá năng lực sinh mã giao diện Web thuần (`HTML/CSS/JS`) của các AI Coding IDE**. Hệ thống điều khiển trực tiếp cửa sổ desktop của 3 công cụ (**Cursor**, **Windsurf / Cascade**, **Visual Studio Code + GitHub Copilot Agent**), kết xuất sản phẩm thực tế qua **Playwright Chromium**, chấm điểm tự động theo 6 nhóm tiêu chí, hỗ trợ đánh giá định tính ẩn danh (`Blind Rating + IRR`) và xuất bộ bảng thống kê chuẩn khóa luận.

> **Nguyên tắc thực nghiệm cốt lõi**: Không gọi trực tiếp API của LLM để sinh mã nguồn. Toàn bộ quá trình sinh code đều thao tác tự động trên giao diện desktop thật của từng IDE qua `BaseIDEAdapter`, tuần tự hóa bằng `AutomationLock` (`ThreadPoolExecutor(max_workers=1)`) để tránh xung đột chuột, bàn phím và clipboard.

> **Lưu ý nền tảng**: Backend bắt buộc chạy **native trên Windows 10/11** với phiên desktop đang mở khóa (không đóng gói phần Desktop GUI Automation vào Linux container vì `pywinauto`, `pywin32`, `ctypes` và `pyperclip` phụ thuộc trực tiếp vào Windows Interactive Desktop Session/UIA và OS Clipboard).

---

## 1. Luồng Thực Nghiệm & Kiến Trúc Tổng Quan

WebGenBench được tổ chức theo kiến trúc **Monorepo + Modular Feature-based** gồm Backend **Python 3.12 + FastAPI + Click CLI**, Engine xử lý độc lập (`ide_automation`, `browser_render`, `evaluator`), CSDL **SQLite (WAL mode)** và Frontend **React 18 + TypeScript + Vite (Material Design 3)**.

```mermaid
flowchart LR
    A["1. Đề bài & Ma trận (T01-T08, 144 Runs)"] --> B["2. IDE GUI Automation (Cursor / Windsurf / VS Code)"]
    B --> C["3. Thu thập & Playwright Render (375 / 768 / 1440px)"]
    C --> D["4. Chấm điểm 6 tiêu chí & SQLite WAL (8 bảng)"]
    D --> E["5. Blind Rating, IRR & Báo cáo Khoa học"]
```

- **Tầng điều phối (`backend/src/modules/`)**: Tổ chức theo nghiệp vụ (*package-by-feature*): `prompt`, `run`, `evaluation`, `benchmark`, `report`, `ws`. Mỗi module tách bạch `router.py`, `schemas.py`, `models.py`, `repository.py` và `service.py`.
- **Tầng Engine (`backend/src/engines/`)**: Tách biệt hoàn toàn khỏi HTTP và CSDL:
  - `ide_automation`: Điều khiển Windows UIA, dán prompt UTF-8 (`CF_UNICODETEXT`) & ảnh mẫu (`CF_DIB`), theo dõi biến động file (`Watchdog`) kết hợp kiểm tra nút dừng UIA và độ lệch điểm ảnh (`Visual RMS Diff`).
  - `browser_render`: Dựng máy chủ tĩnh cục bộ `ThreadingHTTPServer` và kết xuất bằng Playwright Chromium headless ở 3 kích thước màn hình (`375×812`, `768×1024`, `1440×900`), thu thập lỗi console/JS/network và kiểm tra bố cục DOM.
  - `evaluator`: Các hàm thuần túy tính 6 tiêu chí định lượng, trọng số tổng hợp, độ đồng thuận liên đánh giá (IRR), 4 bảng thống kê khoa học và thu thập artifact (`SHA-256`, LOC).
- **Dữ liệu mẫu đối chứng đi kèm**: Kho mã nguồn tích hợp sẵn `outputs/run_001` (`cursor`, `T01`, `text_only`, `566` LOC, `91.94/100` điểm) cùng bộ 8 ảnh thiết kế chuẩn `1440×900` px trong `designs/` để bạn có thể khởi chạy Web Dashboard, soi code/ảnh và xuất thử báo cáo ngay mà chưa cần chạy IDE thật.

---

## 2. Thiết Kế Thực Nghiệm (Ma Trận 144 Lượt Chạy)

Khung thực nghiệm chuẩn được thiết kế theo ma trận đối chứng toàn phần:

```text
3 IDEs × 8 Tasks × 2 Điều kiện Prompt × 3 Lần lặp = 144 Runs
```

- Mỗi lượt chạy có mã định danh `run_id` dạng `{experiment_id}__{ide}__{task_id}__{condition}__r{rep}` và được gán ngẫu nhiên một mã ẩn danh `blind_code` (`Sample #001`–`Sample #144`, mặc định `seed=42`) phục vụ chấm điểm mù.
- Tác vụ sinh code ở mỗi lượt bắt buộc tạo trực tiếp 3 tệp thuần **`index.html`**, **`style.css`**, **`script.js`** ngay tại thư mục gốc workspace (không dùng framework hoặc CDN ngoài).

### 3 Công cụ IDE / AI Agent (`configs/tools.yaml`)

| Mã IDE | Tên IDE | AI Agent | Model cấu hình | Phím tắt (`tools.yaml`) | Ghi chú phiên bản & Adapter |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `cursor` | Cursor | `Cursor Agent` | `claude-3-5-sonnet-20241022` | `ctrl+i` | Hỗ trợ cả chế độ Classic Editor (`Ctrl+Shift+L` / nút `+`) và Agent Canvas. |
| `windsurf` | Windsurf | `Cascade` | `SWE-1.6 Slow` | `ctrl+l` | Hỗ trợ `Windsurf.exe` và Windsurf/Devin Desktop (`3.12.17`), tự chuyển Local Write mode & khóa model Vision cho `text_image`. |
| `vscode` | Visual Studio Code | `GitHub Copilot Agent` | `gpt-4o` | `ctrl+shift+i` | VS Code `1.129.1`, tự chuyển Copilot Chat sang chế độ Agent và tự xử lý hộp thoại xác nhận `Allow`/`Skip` trong khi chạy. |

### 8 Bài tập Benchmark (`tasks/` & `designs/`)

| Task ID | Thư mục | Tên bài tập | Mô tả tiếng Việt | Ảnh tham chiếu (`1440×900`) |
| :--- | :--- | :--- | :--- | :--- |
| `T01` | `tasks/T01_login` | Login Form | Giao diện đăng nhập hiện đại | `designs/T01_reference.png` |
| `T02` | `tasks/T02_registration` | Registration Form | Biểu mẫu đăng ký thành viên đa trường | `designs/T02_reference.png` |
| `T03` | `tasks/T03_dashboard` | Analytics Dashboard | Bảng điều khiển phân tích số liệu KPI | `designs/T03_reference.png` |
| `T04` | `tasks/T04_product_grid` | E-commerce Product Grid | Lưới danh sách sản phẩm thương mại điện tử | `designs/T04_reference.png` |
| `T05` | `tasks/T05_pricing_table` | Pricing Table | Bảng giá dịch vụ và so sánh các gói cước | `designs/T05_reference.png` |
| `T06` | `tasks/T06_user_profile` | User Profile & Settings | Hồ sơ người dùng và cài đặt tài khoản | `designs/T06_reference.png` |
| `T07` | `tasks/T07_checkout_wizard` | Multi-step Checkout Wizard | Quy trình đặt hàng và thanh toán đa bước | `designs/T07_reference.png` |
| `T08` | `tasks/T08_landing_hero` | Landing Page Hero Section | Trang đích giới thiệu sản phẩm công nghệ | `designs/T08_reference.png` |

> Danh sách bài tập có thể mở rộng thêm (`T09`, ...) thông qua trang `/tasks` hoặc API `POST /api/tasks`; bộ sinh ma trận tự động đọc toàn bộ task hiện có trong `tasks/`.

### 2 Điều kiện Prompt
1. **`text_only`**: Chỉ nạp đặc tả văn bản (`tasks/<task>/prompt.txt`) vào khung chat AI Agent qua Windows Clipboard (`CF_UNICODETEXT`).
2. **`text_image`**: Nạp đặc tả văn bản kèm ảnh thiết kế mẫu (`designs/<task_id>_reference.png`) qua Windows Clipboard (`CF_DIB` + `CF_UNICODETEXT`).

---

## 3. Bộ Chấm Điểm, Đánh Giá Ẩn Danh & Báo Cáo Khoa Học

### 6 Nhóm tiêu chí định lượng (`0–100` điểm)

Trọng số mặc định được cấu hình tại [configs/scoring.yaml](configs/scoring.yaml) (tổng các trọng số bắt buộc bằng `1.0`):

| Mã tiêu chí | Trọng số mặc định | Cơ sở đo lường (`backend/src/engines/evaluator/`) |
| :--- | :--- | :--- |
| `html_validity` | `0.15` (15%) | Kiểm tra `<!DOCTYPE html>`, `<html lang>`, `<meta charset>`, `<meta name="viewport">`, `<title>`, trùng lặp `id` và thẻ ngữ nghĩa HTML5 (`main`, `section`, `header`, `footer`, `article`, `nav`, `form`). |
| `accessibility` | `0.20` (20%) | Kiểm tra nhãn `<label>`/`aria-label`/`aria-labelledby` cho input, `alt` cho `<img>`, nhãn nút `<button>`, thẻ `<h1>`, thuộc tính ARIA/form (`aria-*`, `role`, `autocomplete`, `required`) kết hợp kiểm tra DOM từ Playwright (vùng bấm `< 24×24px`, icon mâu thuẫn, độ tương phản `< 4.5:1` WCAG AA). |
| `responsive` | `0.20` (20%) | Phân tích `@media`, `display: flex`/`grid` trong `style.css`; đo tràn ngang (`scrollWidth > clientWidth + 2`) trên 3 viewport (`375×812`, `768×1024`, `1440×900`) và phát hiện lỗi bố cục DOM (`MULTIPLE_VISIBLE_ICONS`, `SIBLING_OVERLAP`, `BUTTON_VERTICAL_MISALIGNMENT`). |
| `design_similarity` | `0.25` (25%) | Chuẩn hóa ảnh chụp `1440px` và `designs/{task_id}_reference.png` về `1440×900`, tính điểm kết hợp toàn khung (`30%`: SSIM + Color Histogram) và vùng Card ROI tự động chuẩn hóa `500×600` (`70%`: ROI SSIM + Color Histogram + tỷ lệ khung hình + mật độ biên Canny). |
| `code_quality` | `0.10` (10%) | Kiểm tra tách biệt 3 tệp `index.html`/`style.css`/`script.js`, hạn chế `inline style` và `inline event` (`on*`), sử dụng biến CSS (`--var`/`:root`), `addEventListener` + logic kiểm tra hợp lệ và tính nhất quán trạng thái `[hidden]`/icon. |
| `runtime_cleanliness` | `0.10` (10%) | Khởi điểm `100` điểm, trừ theo `pageerror` (`-30`), `console.error` (`-15`), `requestfailed` (`-15`) và `console.warning` (`-5`) ghi nhận từ Playwright Chromium. |

Khi điều chỉnh trọng số qua Web UI (`/weights`) hoặc CLI `recalculate-scores`, hệ thống tính lại điểm tổng hợp trực tiếp từ dữ liệu `automatic_metrics` trong SQLite và cập nhật `metrics_report.json` mà không cần chạy lại IDE AI hay Playwright.

### Đánh giá định tính ẩn danh & Độ đồng thuận (Blind Rating + IRR)
- Chuyên gia chấm theo thang Likert `1..5` cho 4 tiêu chí: **Layout**, **Aesthetics**, **Readability**, **Completeness** thông qua `blind_code` (`Sample #001`–`#144`).
- Các endpoint `/api/rating/*` ẩn hoàn toàn thông tin danh tính (`run_id`, `ide_name`, `agent_name`, `model_name`, `prompt_condition`) khỏi cả JSON response lẫn giao diện Web.
- Phân hệ thống kê (`engines/evaluator/agreement.py`) tính **ICC(2,1)**, **Weighted Cohen's Kappa** (quadratic), **Krippendorff's Alpha** (interval), tỷ lệ đồng thuận tuyệt đối (`Exact Agreement %`), lệch tối đa 1 điểm (`Within-1 Point %`), SD giữa người chấm và mức độ đồng thuận theo thang **Landis & Koch**.

### 4 Bảng báo cáo khoa học & CSDL SQLite (8 bảng)
- Khi chạy `export-report` hoặc tải tại `/export`, hệ thống tổng hợp các lượt `SUCCESS` thành 6 tệp `.csv` mã hóa `UTF-8-SIG` (mở trực tiếp trên Microsoft Excel):
  1. `table1_ide_comparison.csv` — Đối sánh 3 IDE (`Mean ± SD`, `Median`, `Min`, `Max`, `N`).
  2. `table2_condition_comparison.csv` — So sánh `text_only` vs `text_image` kèm chênh lệch `Δ`.
  3. `table3_task_breakdown.csv` — Phân tích theo từng bài toán (`T01`–`T08`).
  4. `table4_human_ratings.csv` — Tổng hợp điểm định tính theo IDE.
  5. `table4_inter_rater_agreement.csv` — Bảng chỉ số độ đồng thuận liên đánh giá (IRR).
  6. `master_dataset.csv` — Bảng dữ liệu gốc phẳng sẵn sàng cho Excel / SPSS / R / Python.
- Ngoài ra API `/api/export/json` và `/api/export/markdown` hỗ trợ xuất toàn bộ hồ sơ truy vết JSON và báo cáo Markdown tổng hợp.
- CSDL SQLite (`storage/webgenbench.db`, bật `PRAGMA journal_mode=WAL`, `foreign_keys=ON`, `busy_timeout=5000`) gồm 8 bảng: `experiments`, `tasks`, `runs`, `generated_projects`, `screenshots`, `automatic_metrics`, `scores`, `human_ratings`.

Xem chi tiết tại [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md) và [docs/SCORING_CRITERIA.md](docs/SCORING_CRITERIA.md).

---

## 4. Công Nghệ Sử Dụng (Tech Stack)

| Tầng hệ thống | Công nghệ & Thư viện | Vai trò chính |
| :--- | :--- | :--- |
| **Backend & CLI** | Python `3.12+`, `FastAPI`, `Uvicorn`, `Pydantic v2`, `PyYAML`, `Loguru`, `Click` | REST API chuẩn `ApiResponse` / `ErrorResponse`, WebSocket realtime, CLI 16 lệnh, xác thực cấu hình YAML. |
| **Desktop GUI Automation** | `pywinauto`, `PyAutoGUI`, `pywin32`, `pyperclip`, `ctypes`, `Watchdog`, `Pillow` | Khởi chạy IDE thật, điều khiển cửa sổ UIA, dán prompt UTF-8 & ảnh qua OS Clipboard, phát hiện hoàn tất. |
| **Browser Render & Evaluation** | `Playwright` (Chromium), `http.server`, `OpenCV`, `scikit-image` (SSIM), `BeautifulSoup 4`, `NumPy`, `Pandas`, `tabulate` | Kết xuất 3 viewport (`375px`, `768px`, `1440px`), bắt lỗi runtime, đo tràn ngang/DOM, tính 6 tiêu chí, IRR & xuất báo cáo. |
| **Database** | `SQLAlchemy 2.0`, `SQLite 3` (WAL mode) | Lưu vết 8 bảng quan hệ tại `storage/webgenbench.db`, truy vấn `joinedload` / `selectinload` tránh N+1. |
| **Frontend SPA** | `React 18`, `TypeScript` (strict), `Vite 6`, `Tailwind CSS` (Material Design 3 tokens, `@fontsource/plus-jakarta-sans`, `@fontsource-variable/roboto-flex`), `React Router v6`, `TanStack React Query v5`, `TanStack React Table v8`, `Plotly.js`, `CodeMirror 6`, SVG offline (`Material Symbols`) | Dashboard 8 phân hệ, biểu đồ đa chiều, thanh trượt so sánh ảnh, trình xem mã nguồn đa ngôn ngữ, stream log/job qua WebSocket. |
| **Testing & Lint** | `pytest`, `httpx`, `ESLint` (`no-explicit-any`, `no-console`), `tsc` | 31 ca kiểm thử backend (`unit`, `api`, `e2e` Playwright) và kiểm tra kiểu tĩnh / lint frontend. |

---

## 5. Cấu Trúc Thư Mục Dự Án

```text
WebGenBench/
├── backend/                          # Gói webgenbench-backend (v2.0.0): FastAPI, CLI, Automation & Evaluation
│   ├── pyproject.toml                # Metadata gói Python, dependencies & script `webgenbench`
│   ├── src/
│   │   ├── app.py                    # FastAPI app factory, CORS, /assets/* mounts & SPA fallback
│   │   ├── common/                   # Config loader/writer (PyYAML + Pydantic v2), DB WAL, Exceptions, Loguru, Schemas, DI
│   │   ├── modules/                  # Feature modules: benchmark, evaluation, prompt, report, run, ws
│   │   ├── engines/                  # Độc lập HTTP & DB: ide_automation, browser_render, evaluator
│   │   └── cli/commands.py           # Click CLI mỏng (16 lệnh)
│   └── tests/                        # unit/, api/, e2e/ (pytest + FastAPI TestClient + Playwright)
├── frontend/                         # React 18 + TypeScript (strict) + Vite 6 SPA (Material Design 3)
│   ├── .env.example                  # VITE_API_BASE_URL, VITE_WS_BASE_URL (cho split-origin tùy chọn)
│   ├── eslint.config.js              # ESLint strict (@typescript-eslint/no-explicit-any, no-console)
│   ├── tailwind.config.js            # Token màu Material Design 3 & font chữ self-hosted
│   ├── tsconfig.json                 # TypeScript strict mode
│   ├── vite.config.ts                # Proxy /api, /assets, /ws -> :8000 & manualChunks code-splitting
│   └── src/                          # components/, configs/, constants/, hooks/, lib/, modules/, pages/, routers/, styles/
├── configs/                          # settings.yaml, scoring.yaml, tools.yaml
├── docs/                             # ARCHITECTURE.md, DATABASE_SCHEMA.md, SCORING_CRITERIA.md
├── scripts/                          # Script Windows (.ps1), khởi tạo/kiểm tra DB, inspect UIA, sinh ảnh mẫu
├── tasks/                            # Định nghĩa 8 bài tập T01..T08 (prompt.txt & task_meta.yaml)
├── designs/                          # Bộ 8 ảnh thiết kế mẫu 1440×900 px (T01_reference.png .. T08_reference.png)
├── outputs/                          # Kết quả từng lượt chạy (kèm sẵn mẫu run_001 để kiểm thử nhanh)
├── storage/                          # Lưu tệp CSDL SQLite webgenbench.db
├── logs/                             # Nhật ký thực thi webgenbench.log và ảnh debug automation
├── workspace/                        # Thư mục làm việc sạch tạm thời khi IDE sinh mã (workspace/current_run)
├── main.py                           # Compatibility shim điều hướng tới backend/src/cli/commands.py
├── pytest.ini                        # Cấu hình pytest (testpaths = backend/tests, pythonpath = backend/src)
├── requirements.txt                  # Danh sách phụ thuộc Python
└── README.md
```

---

## 6. Cài Đặt, Cấu Hình & Khởi Chạy

### Yêu cầu hệ thống
- **Hệ điều hành**: Windows 10 / 11 (giữ phiên desktop đang mở khóa khi chạy GUI Automation hoặc kiểm thử clipboard).
- **Runtime**: Python `>= 3.12`, Node.js & npm.
- **Phần mềm IDE** *(chỉ bắt buộc khi chạy thực nghiệm sinh code thật)*: Cursor, Windsurf (hoặc Devin Desktop) và Visual Studio Code đã cài đặt và đăng nhập sẵn AI Agent tương ứng.

### Bước 1: Khởi tạo môi trường Python & Frontend

```powershell
# Di chuyển vào thư mục gốc của repo
cd WebGenBench

# 1. Tạo môi trường ảo .venv và cài đặt các gói phụ thuộc Python
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# Hoặc cài dưới dạng editable package (cung cấp thêm lệnh `webgenbench` trong .venv\Scripts):
# .\.venv\Scripts\python.exe -m pip install -e .\backend[dev]

# 2. Cài đặt trình duyệt Chromium cho Playwright
.\.venv\Scripts\python.exe -m playwright install chromium

# 3. Cài đặt phụ thuộc & build Frontend (React 18 + TypeScript + Vite)
cd frontend
npm.cmd install
npm.cmd run build
cd ..
```

### Bước 2: Kiểm tra cấu hình đường dẫn IDE & Khởi tạo CSDL

Trước khi chạy thực nghiệm với IDE thật trên máy mới, hãy kiểm tra và cập nhật mục `executables` (`cursor`, `windsurf`, `vscode`) trong [configs/settings.yaml](configs/settings.yaml) (hoặc chỉnh trực tiếp trên Web UI tại `/weights` → Tab 2) cho khớp với vị trí cài đặt trên máy Windows của bạn. Các adapter cũng hỗ trợ dò tự động qua `PATH`, `%LOCALAPPDATA%`, `ProgramFiles` và shortcut `.lnk` trên Desktop/Start Menu.

Các tham số mặc định khác trong [configs/settings.yaml](configs/settings.yaml):
- `timing`: `timeout_seconds: 180`, `quiet_period_seconds: 10`, `cooldown_seconds: 10`
- `viewports`: `[375, 768, 1440]`
- `server`: `host: "127.0.0.1"`, `api_port: 8000`, `dashboard_port: 8501`

> **Biến môi trường tùy chọn**:
> - Backend: `WEBGENBENCH_ROOT` (ghi đè đường dẫn gốc repo), `WEBGENBENCH_CORS_ORIGINS` (danh sách origin bổ sung, phân tách bằng dấu phẩy).
> - Frontend (`frontend/.env`, tham khảo [frontend/.env.example](frontend/.env.example)): `VITE_API_BASE_URL`, `VITE_WS_BASE_URL` (để trống khi dùng Vite dev proxy hoặc chạy gộp cùng origin).

```powershell
# Xác thực YAML (configs/*.yaml) bằng Pydantic v2 & kiểm tra thư mục bắt buộc
.\.venv\Scripts\python.exe main.py check-config

# Khởi tạo SQLite WAL (8 bảng tại storage/webgenbench.db) và đồng bộ tasks/ + outputs/run_001
.\.venv\Scripts\python.exe main.py init-db
```

### Bước 3: Khởi động Web Dashboard

- **Chế độ Production gộp** *(FastAPI phục vụ đồng thời API, WebSocket và `frontend/dist` tại `http://127.0.0.1:8501`)*:
  ```powershell
  .\scripts\run_prod.ps1
  # Hoặc chạy trực tiếp khi đã build sẵn frontend/dist:
  .\.venv\Scripts\python.exe main.py dashboard
  ```
- **Chế độ Phát triển (Dev)** *(mở FastAPI `http://127.0.0.1:8000 --reload` ở cửa sổ mới và Vite HMR `http://127.0.0.1:5173` proxy `/api`, `/assets`, `/ws`)*:
  ```powershell
  .\scripts\run_dev.ps1
  ```

---

## 7. Giao Diện Web Dashboard (8 Phân Hệ) & API

Frontend SPA sử dụng hệ thống thiết kế **Material Design 3** (`frontend/src/styles/md3.css`) với 8 tuyến chức năng:

| Đường dẫn UI | Phân hệ (`frontend/src/modules/`) | Chức năng chính |
| :--- | :--- | :--- |
| `/` | `dashboard` (`DashboardPage`) | Tổng quan KPI, bảng xếp hạng toàn bộ lượt chạy và biểu đồ Radar 6 tiêu chí (Plotly). |
| `/tasks` | `prompt_manager` (`PromptManagerPage`) | Xem `T01`–`T08`, tạo bài tập mới, sửa prompt, cập nhật yêu cầu UI/kỹ thuật và tải ảnh tham chiếu mới. |
| `/experiments` | `benchmark_run` + `ide_monitor` | Chạy đơn lẻ (Single Run), chấm điểm lại, sinh ma trận 144 lượt, chạy/tiếp tục/hủy lô an toàn và xem log realtime qua WebSocket. |
| `/inspect` | `comparison` + `code_viewer` | Soi chi tiết từng `run_id`: 4 tab (*So sánh ảnh 3 viewport & thanh trượt 1440px*, *Bảng điểm 6 tiêu chí & lỗi*, *Trình xem CodeMirror 6*, *Lỗi Runtime*). |
| `/rating` | `evaluation_config` (`BlindRatingPage`) | Chấm điểm định tính ẩn danh Likert `1–5` theo `Sample #xxx` và xem tab độ đồng thuận liên đánh giá (IRR). |
| `/analytics` | `reports` (`AnalyticsPage`) | Hiển thị 4 bảng thống kê khoa học (`Mean ± SD`), độ đồng thuận IRR, bộ lọc IDE/Task/Điều kiện và biểu đồ Plotly đa chiều. |
| `/weights` | `evaluation_config` (`ScoringConfigPage`) | Tinh chỉnh trọng số 6 tiêu chí (kiểm tra tổng `= 1.0`, mô phỏng tức thì trên trình duyệt, lưu & tái tính toàn SQLite), khôi phục mặc định, cấu hình đường dẫn `.exe`, timing và model/agent. |
| `/export` | `reports` (`ExportCenterPage`) | Xem trước `master_dataset` và tải trực tiếp 6 tệp `.csv` (`UTF-8-SIG`), Full Traces `.json` và Báo cáo tổng hợp `.md`. |

### Các nhóm Endpoint Backend chính (`backend/src/app.py`)
- **REST API**: `/api/health`, `/api/overview`, `/api/tasks/*`, `/api/experiments/*`, `/api/jobs/*`, `/api/runs/*`, `/api/rating/*`, `/api/analytics/*`, `/api/config/*`, `/api/export/*`, `/api/logs/recent`.
- **Tài liệu API tương tác**: `/docs` (Swagger UI) và `/redoc` (ReDoc) khi backend đang chạy.
- **WebSocket**: `/ws/jobs/{job_id}` (tiến độ job realtime), `/ws/logs` (stream nhật ký từ `logs/webgenbench.log`).
- **Tài nguyên tĩnh**: `/assets/designs` → `designs/`, `/assets/outputs` → `outputs/`, `/spa-assets` → `frontend/dist/spa-assets/` (cùng SPA fallback khi chạy chế độ gộp).

---

## 8. Quy Trình Thực Nghiệm & Danh Mục Lệnh CLI / Scripts

### Quy trình chạy thực nghiệm chuẩn bằng CLI

```powershell
# 1. Kiểm tra IDE trên Windows (đường dẫn, mở thử, chụp UI tree)
.\.venv\Scripts\python.exe main.py test-ide -i vscode -a smoke-test

# 2. Chạy thử nghiệm 1 lượt khép kín (IDE -> Playwright render -> Chấm 6 tiêu chí -> SQLite)
.\.venv\Scripts\python.exe main.py run-once -i cursor -t T01 -c text_only

# 3. Sinh ma trận 144 lượt chạy kèm mã ẩn danh (seed=42)
.\.venv\Scripts\python.exe main.py generate-matrix --experiment-id exp_main_144

# 4. Thực thi hàng loạt theo lô (ví dụ chạy 2 lượt đầu của VS Code, có thể tiếp tục hoặc retry)
.\.venv\Scripts\python.exe main.py run-batch -e exp_main_144 -i vscode -l 2
.\.venv\Scripts\python.exe main.py batch-status -e exp_main_144

# 5. Xuất bộ 6 tệp báo cáo CSV (UTF-8-SIG) phục vụ khóa luận
.\.venv\Scripts\python.exe main.py export-report -e exp_main_144 -o outputs/reports
```

### Danh mục 16 lệnh Click CLI (`backend/src/cli/commands.py`)

*(Nếu đã cài `pip install -e .\backend[dev]`, có thể dùng `.\.venv\Scripts\webgenbench.exe` thay cho `.\.venv\Scripts\python.exe main.py`.)*

| Nhóm | Lệnh | Chức năng & Tùy chọn chính | Ví dụ |
| :--- | :--- | :--- | :--- |
| **Cấu hình & DB** | `check-config` | Xác thực `configs/*.yaml` bằng Pydantic v2 & kiểm tra thư mục bắt buộc | `.\.venv\Scripts\python.exe main.py check-config` |
| | `init-db` | Khởi tạo CSDL SQLite (WAL + FK) và đồng bộ `tasks/` & `outputs/` | `.\.venv\Scripts\python.exe main.py init-db` |
| **Bài tập** | `list-tasks` | Đồng bộ và liệt kê toàn bộ bài tập Benchmark trong SQLite | `.\.venv\Scripts\python.exe main.py list-tasks` |
| | `show-task` | Xem chi tiết yêu cầu UI, kỹ thuật và prompt (`-t/--task-id`) | `.\.venv\Scripts\python.exe main.py show-task -t T01` |
| **Kiểm thử IDE** | `test-ide` | Kiểm tra IDE (`-i cursor\|windsurf\|vscode`, `-a smoke-test\|check-path\|launch\|inspect\|close\|test-prompt`, `-c text_only\|text_image`) | `.\.venv\Scripts\python.exe main.py test-ide -i vscode -a smoke-test` |
| **Thực thi Run** | `run-once` | Chạy trọn vẹn 1 lượt (`-i`, `-t`, `-c`, `-r/--run-id`, `--timeout`, `--quiet`, `--skip-eval`) | `.\.venv\Scripts\python.exe main.py run-once -i cursor -t T01 -c text_only` |
| | `generate-matrix` | Sinh ma trận 144 lượt `PENDING` kèm mã ẩn danh (`-e`, `-n/--repetitions`, `--seed`, `--overwrite`) | `.\.venv\Scripts\python.exe main.py generate-matrix` |
| | `batch-status` | In tiến độ chiến dịch theo trạng thái & từng IDE (`-e`, `-i`, `-t`) | `.\.venv\Scripts\python.exe main.py batch-status -e exp_main_144` |
| | `run-batch` | Thực thi tuần tự các lượt `PENDING` gom theo IDE (`-e`, `-i`, `-t`, `-l/--limit`, `--retry-failed`, `--resume/--no-resume`) | `.\.venv\Scripts\python.exe main.py run-batch -i vscode -l 2` |
| **Kết xuất & Điểm** | `render` | Kết xuất Playwright 3 viewports, bắt lỗi console/JS/network (`-r/--run-id`) | `.\.venv\Scripts\python.exe main.py render -r run_001` |
| | `evaluate` | Chạy bộ máy chấm điểm 6 tiêu chí và đồng bộ SQLite (`-r/--run-id`, `-t/--task`) | `.\.venv\Scripts\python.exe main.py evaluate -r run_001` |
| | `recalculate-scores` | Tính lại điểm tổng hợp toàn bộ SQLite & `metrics_report.json` theo `configs/scoring.yaml` | `.\.venv\Scripts\python.exe main.py recalculate-scores` |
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
| `scripts/generate_all_reference_designs.py` | Sinh bộ 8 ảnh thiết kế mẫu chuẩn `1440×900` px (`designs/T01_reference.png`–`T08_reference.png`) bằng Playwright *(thay thế cho script thử nghiệm cũ `designs/generate_reference.py`)*. |

---

## 9. Kiểm Thử & Kiểm Tra Chất Lượng Mã Nguồn

```powershell
# Backend: Unit tests + FastAPI API integration tests + Playwright SPA E2E (31 ca kiểm thử)
.\.venv\Scripts\python.exe -m pytest -v

# Frontend: TypeScript strict check + ESLint (no explicit any, no console) + Vite Production Build
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit
npm.cmd run lint
npm.cmd run build
```

> **Lưu ý khi chạy test**:
> - Giữ phiên màn hình Windows đang mở khóa để các bài kiểm thử clipboard (`backend/tests/unit/test_ide_adapters.py`) truy cập được OS Clipboard.
> - Đảm bảo đã chạy `npm.cmd run build` trong `frontend/` để `test_e2e_react_spa_all_pages` (`backend/tests/e2e/test_e2e_web.py`) kiểm thử đầy đủ cả 8 trang SPA bằng Playwright thay vì bị `skip`.

---

## 10. Tài Liệu Chi Tiết

- [Kiến trúc hệ thống (ARCHITECTURE.md)](docs/ARCHITECTURE.md)
- [Lược đồ cơ sở dữ liệu (DATABASE_SCHEMA.md)](docs/DATABASE_SCHEMA.md)
- [Tiêu chí chấm điểm & IRR (SCORING_CRITERIA.md)](docs/SCORING_CRITERIA.md)
