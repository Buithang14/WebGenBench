# Tiêu Chí Chấm Điểm Định Lượng & Định Tính (WebGenBench Scoring)

Toàn bộ bộ chấm điểm nằm ở `backend/src/engines/evaluator/` dưới dạng các hàm thuần túy (**pure functions**), tách biệt hoàn toàn khỏi HTTP và CSDL, cấu hình trọng số tại `configs/scoring.yaml` (tổng trọng số bắt buộc bằng `1.0`).

## 1. 6 Nhóm Tiêu Chí Định Lượng Tự Động (0 – 100 điểm)

| Mã tiêu chí | Tên hiển thị | Trọng số mặc định | Cơ sở đo lường & công nghệ |
|-------------|--------------|-------------------|----------------------------|
| `html_validity` | HTML Validity | `0.15` (15%) | BeautifulSoup 4 + `html5lib`: kiểm tra `DOCTYPE`, thẻ ngữ nghĩa (`main`, `header`, `section`, `form`, `nav`), trùng lặp `id`, thuộc tính meta viewport/title/charset. |
| `accessibility` | Accessibility (a11y) | `0.20` (20%) | Kiểm tra `alt` cho `<img>`, `<label for>` cho input/form, phân cấp heading (`h1`..`h6`), nhãn nút/liên kết, kết hợp phát hiện lỗi tương phản màu DOM khi render. |
| `responsive` | Responsive Design | `0.20` (20%) | Kết hợp phân tích CSS (`@media`, flexbox/grid, đơn vị tương đối) và đo DOM thực trên Playwright tại 3 viewport `375px`, `768px`, `1440px` (kiểm tra `scrollWidth > clientWidth`). |
| `design_similarity` | Design Similarity | `0.25` (25%) | OpenCV + `scikit-image` SSIM: đối sánh ảnh chụp viewport `1440px` với ảnh thiết kế chuẩn `designs/{task_id}_reference.png` (SSIM, Histogram tương quan màu sắc, Edge alignment). |
| `code_quality` | Code Quality | `0.10` (10%) | Phân tách sạch HTML/CSS/JS, hạn chế `inline style` và `inline event` (`onclick=...`), sử dụng biến CSS (`--var`), không có thẻ rỗng/mã chết thừa. |
| `runtime_cleanliness` | Runtime Cleanliness | `0.10` (10%) | Trừ điểm dựa trên `pageerror` (lỗi JS chưa bắt), `console.error`, `requestfailed` và `console.warning` thu thập bởi Playwright Chromium. |

Công thức điểm tổng hợp:

$$
S_{\text{total}} = \operatorname{clamp}\left(\sum_{k=1}^{6} w_k \cdot s_k,\; 0,\; 100\right), \quad \sum_{k=1}^{6} w_k = 1.0
$$

Khi thay đổi trọng số trong `configs/scoring.yaml` (qua Web UI hoặc CLI `recalculate-scores`), hệ thống tái tính toán trực tiếp từ `automatic_metrics` trong SQLite và cập nhật `metrics_report.json` mà không cần chạy lại IDE AI hay Playwright.

## 2. Đánh Giá Định Tính Ẩn Danh & Độ Đồng Thuận (Blind Rating + IRR)

- Thang điểm Likert `1..5` cho 4 tiêu chí: **Layout**, **Aesthetics**, **Readability**, **Completeness** (`average_rating` là trung bình cộng 4 tiêu chí).
- Thống kê độ đồng thuận liên đánh giá (Inter-Rater Reliability — `engines/evaluator/agreement.py`):
  - **ICC(2,1)**: Intraclass Correlation Coefficient two-way random absolute agreement.
  - **Weighted Cohen's Kappa** (quadratic weights).
  - **Krippendorff's Alpha** (interval metric).
  - Phân loại mức độ theo thang **Landis & Koch**: Kém (`<=0.20`), Trung bình (`<=0.40`), Khá (`<=0.60`), Tốt (`<=0.80`), Rất tốt (`>0.80`).
