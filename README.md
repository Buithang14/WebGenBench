# WebGenBench — Hệ Thống Đánh Giá Năng Lực Sinh Giao Diện Web Của Các AI Coding IDE

**WebGenBench** là nền tảng nghiên cứu khoa học chạy trên Windows (Python 3.12), điều khiển trực tiếp giao diện thật của 3 IDE tích hợp AI Coding Agent (**Cursor**, **Windsurf + Cascade**, **VS Code + GitHub Copilot Agent**) để thực nghiệm, chấm điểm tự động 6 tiêu chí, đánh giá định tính ẩn danh và xuất bảng thống kê chuẩn báo cáo khoa học.

> **Nguyên tắc thực nghiệm cốt lõi**: Tuyệt đối không gọi trực tiếp API của LLM để sinh mã nguồn; toàn bộ quy trình đều tự động hóa thao tác trên cửa sổ IDE thật qua `IDEAdapter`, lưu vết đầy đủ trong SQLite và cấu hình tập trung tại thư mục `config/`.

---

## 1. Tổng Quan Kiến Trúc 6 Phân Hệ

| STT | Phân hệ | Thư mục / Module chính | Vai trò |
| :-: | :--- | :--- | :--- |
| **1** | **Cấu hình & Quản lý Bài toán** | `config/`, `tasks/`, `designs/`, `experiment/task_loader.py` | Nạp tham số YAML (`settings.yaml`, `tools.yaml`, `scoring.yaml`), 8 bài tập benchmark (`T01` → `T08`) kèm ảnh thiết kế tham chiếu `1440×900` px. |
| **2** | **Tự động hóa Desktop GUI IDE** | `automation/` (`cursor/`, `windsurf/`, `vscode/`, `clipboard_helper.py`, `completion_detector.py`) | Khởi chạy IDE thật, tiêm prompt UTF-8 / ảnh `CF_DIB` qua clipboard OS, phát hiện hoàn tất bằng Watchdog + Visual RMS Diff + UIA, lưu file và đóng IDE sạch sẽ. |
| **3** | **Điều phối Thực nghiệm & Thu thập** | `experiment/` (`single_runner.py`, `matrix_generator.py`, `batch_runner.py`), `collection/` | Sinh ma trận **144 lượt chạy** (`3 IDE × 8 Task × 2 Điều kiện × 3 Lặp`), chạy hàng loạt gom theo IDE, nghỉ `cooldown_seconds`, cô lập lỗi & `--resume`, thu thập mã nguồn kèm SHA-256 và LOC. |
| **4** | **Kết xuất Trình duyệt & Chấm 6 Tiêu chí** | `rendering/`, `metrics/`, `scoring/` (`calculator.py`, `report_stats.py`) | Render Playwright Chromium trên 3 viewport (`375px`, `768px`, `1440px`), chấm 6 tiêu chí định lượng (`0–100`), tính điểm trọng số động và tổng hợp 4 bảng thống kê `Mean ± SD` chuẩn khóa luận. |
| **5** | **Đánh giá Định tính & Độ đồng thuận** | `qualitative/` (`blind_mapper.py`, `agreement.py`) | Gán mã ẩn danh `Sample #001` → `Sample #144` bằng seed cố định, tính độ tin cậy liên đánh giá: **ICC(2,1)**, **Weighted Cohen's Kappa**, **Krippendorff's Alpha**, SD liên đánh giá và phân loại **Landis & Koch**. |
| **6** | **CSDL SQLite & Web Dashboard** | `storage/` (8 bảng ORM trong `webgenbench.db`), `dashboard/` (Streamlit Material Design 3) | Lưu vết toàn bộ quan hệ thực thể (`experiments`, `tasks`, `runs`, `generated_projects`, `screenshots`, `automatic_metrics`, `scores`, `human_ratings`) và trực quan hóa, điều khiển, xuất CSV `UTF-8-SIG` trên trình duyệt. |

### Ma trận thực nghiệm chuẩn (144 lượt)
- **3 Công cụ IDE** (cấu hình trong `config/tools.yaml`):
  - `cursor` — Cursor (`Cursor Agent`, model cố định `claude-3-5-sonnet-20241022`)
  - `windsurf` — Windsurf (`Cascade`, model Vision cố định `SWE-1.6 Slow`)
  - `vscode` — Visual Studio Code (`GitHub Copilot Agent`, model cố định `gpt-4o`)
- **8 Bài tập Benchmark** (`tasks/T01_login` → `T08_landing_hero`):
  1. `T01` — Login Form
  2. `T02` — Registration Form
  3. `T03` — Analytics Dashboard
  4. `T04` — E-commerce Product Grid
  5. `T05` — Pricing Table
  6. `T06` — User Profile & Settings
  7. `T07` — Multi-step Checkout Wizard
  8. `T08` — Landing Page Hero Section
- **2 Điều kiện đầu vào**: `text_only` (chỉ văn bản đặc tả) và `text_image` (văn bản + ảnh mẫu tham chiếu `designs/T0X_reference.png`).
- **3 Lần lặp (`repetitions = 3`)**: Kiểm soát phương sai ngẫu nhiên của mô hình sinh mã.

---

## 2. Cài Đặt Môi Trường & Mở Web Dashboard

### Yêu cầu hệ thống
- **Hệ điều hành**: Windows 10 / 11 (bắt buộc để tự động hóa cửa sổ Desktop của 3 IDE qua Win32 / UIA).
- **Python**: `3.12+`
- Đã cài đặt và đăng nhập sẵn các IDE muốn thực nghiệm (`Cursor`, `Windsurf`, `VS Code + GitHub Copilot`).

### Cài đặt nhanh
```powershell
# 1. Di chuyển tới thư mục dự án
cd E:\WEBGENBENCH

# 2. Tạo và kích hoạt môi trường ảo (khuyến nghị)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Cài đặt các gói phụ thuộc Python
pip install -r requirements.txt

# 4. Cài đặt trình duyệt Chromium cho Playwright
playwright install chromium

# 5. Kiểm tra cấu hình, đường dẫn .exe và khởi tạo CSDL SQLite
python main.py check-config
python main.py init-db
```

### Khởi động Giao diện Web Dashboard (Streamlit)
```powershell
# Cách 1: Chạy trực tiếp bằng Streamlit
streamlit run dashboard/app.py

# Cách 2: Chạy qua CLI của WebGenBench
python main.py dashboard
```
Mở trình duyệt tại **`http://localhost:8501`**. Các trang chức năng chính:
- `/` (**Tổng Quan**): KPI tổng hợp, xếp hạng lượt chạy và biểu đồ Radar 6 tiêu chí.
- `/tasks` (**Quản Lý Bài Tập**): Quản lý 8 bài tập `T01`–`T08`, prompt và ảnh tham chiếu.
- `/experiments` (**Điều Khiển Thí Nghiệm**): Chạy đơn lẻ, sinh ma trận 144 lượt, xem thanh tiến độ từng IDE và kích hoạt `Run / Resume Batch`.
- `/inspect` (**Chi Tiết Lần Chạy**): So sánh ảnh tham chiếu vs 3 viewport (`375px`, `768px`, `1440px`), bảng lỗi và mã nguồn.
- `/rating` (**Chấm Điểm Ẩn Danh**): Chấm mù theo `blind_code` (`Sample #xxx`) trên 4 tiêu chí định tính (thang 1–5).
- `/analytics` (**Phân Tích & Báo Cáo**): Xem 4 bảng thống kê `Mean ± SD`, chỉ số độ đồng thuận (`ICC`, `Weighted Kappa`, `Krippendorff's Alpha`), biểu đồ so sánh và tải `.CSV` (`UTF-8-SIG`).
- `/weights` (**Cấu Hình & Trọng Số**): Tinh chỉnh trọng số 6 tiêu chí và tính lại điểm toàn bộ CSDL.
- `/export` (**Trung Tâm Xuất Dữ Liệu**): Tải nhanh 4 bảng khoa học `.CSV` (mở trực tiếp bằng Microsoft Excel không lỗi font), `master_dataset.csv`, hồ sơ `.JSON` và báo cáo `.MD`.

---

## 3. Bảng Tra Cứu Nhanh Các Lệnh CLI

| Lệnh CLI | Mục đích | Ví dụ sử dụng |
| :--- | :--- | :--- |
| `check-config` | Kiểm tra toàn bộ cấu hình YAML, trọng số và đường dẫn `.exe` | `python main.py check-config` |
| `init-db` | Khởi tạo CSDL SQLite (8 bảng) và đồng bộ dữ liệu từ `tasks/` & `outputs/` | `python main.py init-db` |
| `show-task` | Xem chi tiết đề bài, yêu cầu và ảnh tham chiếu của bài tập | `python main.py show-task -t T01` |
| `test-ide` | Kiểm thử mở cửa sổ / smoke-test một IDE thật | `python main.py test-ide -i vscode -a smoke-test` |
| `generate-matrix` | Sinh ma trận 144 lượt `PENDING` kèm mã ẩn danh `Sample #001`–`#144` | `python main.py generate-matrix --experiment-id exp_main_144` |
| `run-once` | Chạy khép kín 1 lượt đơn lẻ (mở IDE → sinh code → render → chấm điểm) | `python main.py run-once -i vscode -t T01 -c text_only` |
| `run-batch` | Chạy hàng loạt các lượt `PENDING` (gom theo IDE, tự chấm điểm, hỗ trợ `--resume` & `--retry-failed`) | `python main.py run-batch -e exp_main_144 -i vscode -t T01 --limit 2` |
| `batch-status` | Xem tiến độ chi tiết (`SUCCESS`, `PENDING`, `TIMEOUT`, `FAILED`, %) theo từng IDE | `python main.py batch-status --experiment-id exp_main_144` |
| `render` | Kết xuất lại Playwright 3 viewport cho một lượt chạy | `python main.py render -r run_001` |
| `evaluate` | Chấm lại 6 tiêu chí định lượng và đồng bộ SQLite cho một lượt chạy | `python main.py evaluate -r run_001` |
| `recalculate-scores` | Tính lại điểm tổng hợp toàn bộ CSDL theo trọng số mới trong `config/scoring.yaml` | `python main.py recalculate-scores` |
| `inspect-run` | Truy vết đầy đủ hồ sơ 1 lượt chạy từ SQLite | `python main.py inspect-run -r run_001` |
| `export-report` | Xuất 4 bảng thống kê báo cáo khoa học (`Mean ± SD`, Δ, 8 Task, Human Ratings & IRR) + `master_dataset.csv` chuẩn `UTF-8-SIG` | `python main.py export-report --output-dir outputs/reports` |
| `dashboard` | Khởi chạy giao diện Web Streamlit trên trình duyệt | `python main.py dashboard --port 8501` |

---

## 4. Bộ 4 Bảng Báo Cáo Khoa Học Xuất Ra (`export-report`)

Khi chạy `python main.py export-report --output-dir outputs/reports` (có thể lọc thêm `--experiment-id exp_main_144`), hệ thống chỉ tổng hợp các lượt `SUCCESS` và xuất 6 tệp `.CSV` mã hóa `utf-8-sig`:

1. `table1_ide_comparison.csv` — **Bảng 1**: Đối sánh 3 công cụ IDE (`Mean ± SD`, `Median`, `Min`, `Max`, `N`) cho Điểm tổng hợp, 6 tiêu chí thành phần, Thời gian (s) và LOC.
2. `table2_condition_comparison.csv` — **Bảng 2**: So sánh `text_only` vs `text_image` cùng mức chênh lệch $\Delta = \text{text\_image} - \text{text\_only}$ theo từng IDE và từng tiêu chí.
3. `table3_task_breakdown.csv` — **Bảng 3**: Phân tích `Mean ± SD` điểm tổng hợp của từng IDE trên 8 bài toán (`T01` → `T08`).
4. `table4_human_ratings.csv` — **Bảng 4a**: Tổng hợp đánh giá định tính của con người (giải mã `blind_code` → `ide_name`) trên 4 tiêu chí (`Layout`, `Aesthetics`, `Readability`, `Completeness`).
5. `table4_inter_rater_agreement.csv` — **Bảng 4b**: Độ đồng thuận liên đánh giá (**ICC(2,1)**, **Weighted Cohen's Kappa**, **Krippendorff's Alpha**, SD giữa người chấm, phân loại Landis & Koch).
6. `master_dataset.csv` — Toàn bộ bảng dữ liệu gốc phẳng của các lượt `SUCCESS` sẵn sàng phân tích trên Excel / SPSS / R / Python.

---

## 5. Kiểm Thử Tự Động (`pytest`)

```powershell
pytest -v
```

> Lưu ý khi chạy `pytest`: giữ màn hình Windows đang mở khóa để `tests/test_clipboard_helper.py` truy cập được Clipboard hệ điều hành, và đảm bảo các file `.exe` khai báo trong `config/settings.yaml` tồn tại hợp lệ.
