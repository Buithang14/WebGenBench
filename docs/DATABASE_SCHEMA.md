# Lược Đồ Cơ Sở Dữ Liệu SQLite 3 (WAL Mode — 8 Bảng)

CSDL được khởi tạo qua `backend/src/common/database/session.py` (`DatabaseSessionManager`) sử dụng SQLAlchemy 2.0 với các `PRAGMA` bắt buộc ngay khi mở kết nối:

- `PRAGMA journal_mode=WAL;` (tăng khả năng đọc/ghi đồng thời giữa FastAPI, Job Worker và CLI)
- `PRAGMA foreign_keys=ON;` (ràng buộc toàn vẹn khóa ngoại)
- `PRAGMA busy_timeout=5000;` (tránh lỗi `database is locked` trong môi trường đa luồng)

## Danh sách 8 Bảng Cốt Lõi

| STT | Tên Bảng | ORM Model | Module Sở Hữu | Khóa Ngoại & Vai Trò |
|-----|----------|-----------|---------------|----------------------|
| 1 | `experiments` | `Experiment` | `modules.benchmark` | Lưu chiến dịch thực nghiệm (VD: `exp_main_144`), snapshot YAML cấu hình, trạng thái (`PENDING`, `RUNNING`, `PAUSED`, `IN_PROGRESS`, `COMPLETED`). |
| 2 | `tasks` | `Task` | `modules.prompt` | Danh mục bài tập benchmark (`T01`–`T08`+), prompt văn bản, ảnh tham chiếu, yêu cầu UI/kỹ thuật (JSON). |
| 3 | `runs` | `Run` | `modules.run` | Từng lượt sinh giao diện (`run_id`, `experiment_id -> experiments.id`, `task_id -> tasks.task_id`, `ide_name`, `agent_name`, `model_name`, `prompt_condition`, `repetition_num`, `duration_seconds`, `status`, `blind_code`). |
| 4 | `generated_projects` | `GeneratedProject` | `modules.run` | Quan hệ 1-1 với `runs` (`run_id -> runs.id`): lưu `folder_path`, `entry_html_file`, `file_count`, `total_lines_of_code`, `sha256_hash`, `files_json`. |
| 5 | `screenshots` | `Screenshot` | `modules.run` | Quan hệ 1-N với `runs` (`run_id -> runs.id`): lưu ảnh chụp 3 viewport (`375`, `768`, `1440`), cờ `has_horizontal_overflow`, `layout_audit_json`. |
| 6 | `automatic_metrics` | `AutomaticMetric` | `modules.evaluation` | Quan hệ 1-N với `runs` (`run_id -> runs.id`): chi tiết 6 tiêu chí (`raw_score`, `raw_value_json`, `issues_json`). |
| 7 | `scores` | `Score` | `modules.evaluation` | Quan hệ 1-1 với `runs` (`run_id -> runs.id`): 6 điểm thành phần, `weighted_total_score`, `weights_snapshot_json`, `updated_at`. |
| 8 | `human_ratings` | `HumanRating` | `modules.evaluation` | Quan hệ 1-N với `runs` (`run_id -> runs.id`): phiếu chấm định tính ẩn danh (`blind_code`, `rater_id`, `layout_score`, `aesthetics_score`, `readability_score`, `completeness_score`, `average_rating`, `comment`). |

## Chính Sách Truy Vấn & Bảo Mật Khoa Học

- Mọi truy vấn tập hợp (`list_all_runs`, `get_run_full_trace`, `load_master_dataset`, `list_experiments`) đều sử dụng `joinedload` / `selectinload` hoặc `GROUP BY` nhằm loại bỏ hoàn toàn N+1 queries.
- Các endpoint Blind Rating (`/api/rating/*`) tuyệt đối chỉ truy vấn và phản hồi theo `blind_code` (`Sample #001`), không bao giờ trả `run_id`, `ide_name`, `agent_name`, `model_name` hay `prompt_condition`.
