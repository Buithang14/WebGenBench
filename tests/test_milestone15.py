"""tests/test_milestone15.py
Kiểm thử tự động cho Milestone 15:
- Độ đồng thuận liên đánh giá (ICC(2,1), Weighted Cohen's Kappa, Krippendorff's Alpha, Landis & Koch)
- Bộ tổng hợp 4 bảng báo cáo khoa học (scoring/report_stats.py) & xuất CSV UTF-8-SIG
- Lệnh CLI `python main.py export-report`
"""

from pathlib import Path
import numpy as np
import pandas as pd
from click.testing import CliRunner

from qualitative.agreement import (
    classify_agreement_landis_koch,
    compute_icc_2_1,
    compute_weighted_cohens_kappa,
    compute_krippendorff_alpha,
    compute_agreement_from_records,
    compute_inter_rater_agreement,
)
from scoring.report_stats import (
    format_mean_sd,
    generate_all_report_tables,
    export_research_reports,
)
from storage.db_manager import DBManager
from storage.models import (
    Experiment,
    GeneratedProject,
    HumanRating,
    Run,
    Score,
    Task,
)
import main as main_cli


def _seed_sample_db(tmp_path: Path) -> DBManager:
    """Tạo CSDL SQLite tạm đầy đủ 3 IDE, 2 điều kiện, lượt PENDING/FAILED và HumanRating từ 2 rater."""
    db = DBManager(db_path=tmp_path / "m15_test.db")
    db.init_db()

    with db.get_session() as session:
        exp = Experiment(name="exp_m15_demo", description="Demo M15", status="IN_PROGRESS")
        session.add(exp)
        session.flush()

        for idx in range(1, 9):
            tid = f"T0{idx}"
            if session.get(Task, tid) is None:
                session.add(Task(task_id=tid, name=f"Task {tid}", prompt_text=f"Prompt {tid}"))
        session.flush()

        # Dữ liệu mẫu có chủ đích để kiểm chứng chính xác Mean ± SD và Delta
        sample_runs = [
            # (run_id, ide, task, cond, status, total, design, dur, loc, blind)
            ("r_cur_t1_txt", "cursor", "T01", "text_only", "SUCCESS", 80.0, 70.0, 40.0, 200, "Sample #001"),
            ("r_cur_t1_img", "cursor", "T01", "text_image", "SUCCESS", 90.0, 88.0, 50.0, 240, "Sample #002"),
            ("r_win_t1_txt", "windsurf", "T01", "text_only", "SUCCESS", 75.0, 65.0, 30.0, 180, "Sample #003"),
            ("r_win_t1_img", "windsurf", "T01", "text_image", "SUCCESS", 85.0, 80.0, 35.0, 210, "Sample #004"),
            ("r_vsc_t2_txt", "vscode", "T02", "text_only", "SUCCESS", 88.0, 82.0, 60.0, 300, "Sample #005"),
            ("r_vsc_t2_img", "vscode", "T02", "text_image", "SUCCESS", 94.0, 92.0, 70.0, 320, "Sample #006"),
            # Các lượt không SUCCESS phải bị loại trừ khỏi 4 bảng thống kê
            ("r_cur_pending", "cursor", "T03", "text_only", "PENDING", 0.0, 0.0, 0.0, 0, "Sample #007"),
            ("r_win_failed", "windsurf", "T03", "text_image", "FAILED", 0.0, 0.0, 12.0, 0, "Sample #008"),
        ]

        for rid, ide, tid, cond, status, tot, des, dur, loc, blind in sample_runs:
            run_obj = Run(
                id=rid,
                experiment_id=exp.id,
                ide_name=ide,
                agent_name=f"{ide}_agent",
                model_name="fixed_model",
                task_id=tid,
                prompt_condition=cond,
                repetition_num=1,
                prompt_used="demo prompt",
                duration_seconds=dur,
                status=status,
                blind_code=blind,
            )
            session.add(run_obj)
            session.flush()

            if status == "SUCCESS":
                session.add(
                    GeneratedProject(
                        run_id=rid,
                        folder_path=f"outputs/{rid}/project",
                        entry_html_file="index.html",
                        file_count=3,
                        total_lines_of_code=loc,
                        sha256_hash="a" * 64,
                        files_json='["index.html","style.css","script.js"]',
                    )
                )
                session.add(
                    Score(
                        run_id=rid,
                        html_validity_score=95.0,
                        accessibility_score=90.0,
                        responsive_score=100.0,
                        design_similarity_score=des,
                        code_quality_score=92.0,
                        runtime_cleanliness_score=100.0,
                        weighted_total_score=tot,
                        weights_snapshot_json="{}",
                    )
                )

        # Thêm đánh giá định tính từ 2 chuyên gia độc lập trên 4 mẫu (đồng thuận cao)
        human_data = [
            ("r_cur_t1_txt", "Sample #001", "rater_A", 4, 4, 5, 4, 4.25),
            ("r_cur_t1_txt", "Sample #001", "rater_B", 4, 4, 5, 4, 4.25),
            ("r_cur_t1_img", "Sample #002", "rater_A", 5, 5, 5, 5, 5.0),
            ("r_cur_t1_img", "Sample #002", "rater_B", 5, 4, 5, 5, 4.75),
            ("r_win_t1_txt", "Sample #003", "rater_A", 3, 3, 4, 3, 3.25),
            ("r_win_t1_txt", "Sample #003", "rater_B", 3, 3, 4, 4, 3.5),
            ("r_vsc_t2_img", "Sample #006", "rater_A", 5, 5, 4, 5, 4.75),
            ("r_vsc_t2_img", "Sample #006", "rater_B", 5, 5, 4, 5, 4.75),
        ]
        for rid, bcode, rater, l_s, a_s, rd_s, c_s, avg_s in human_data:
            session.add(
                HumanRating(
                    run_id=rid,
                    blind_code=bcode,
                    rater_id=rater,
                    layout_score=l_s,
                    aesthetics_score=a_s,
                    readability_score=rd_s,
                    completeness_score=c_s,
                    average_rating=avg_s,
                )
            )

    return db


def test_inter_rater_agreement_perfect_partial_and_insufficient():
    # 1. Đồng thuận tuyệt đối = 1.0
    perfect_mat = np.array([[1, 1], [2, 2], [3, 3], [4, 4], [5, 5]], dtype=float)
    icc_perf = compute_icc_2_1(perfect_mat)
    kappa_perf = compute_weighted_cohens_kappa([1, 2, 3, 4, 5], [1, 2, 3, 4, 5])
    alpha_perf = compute_krippendorff_alpha(perfect_mat)

    assert icc_perf == 1.0
    assert kappa_perf == 1.0
    assert alpha_perf == 1.0
    assert classify_agreement_landis_koch(1.0) == "Rất tốt"
    assert classify_agreement_landis_koch(0.72) == "Tốt"
    assert classify_agreement_landis_koch(0.50) == "Khá"
    assert classify_agreement_landis_koch(0.30) == "Trung bình"
    assert classify_agreement_landis_koch(0.10) == "Kém"
    assert classify_agreement_landis_koch(None) == "Chưa đủ dữ liệu"

    # 2. Đồng thuận một phần (0 < coeff < 1)
    partial_mat = np.array([[1, 2], [2, 2], [3, 4], [4, 4], [5, 4]], dtype=float)
    icc_part = compute_icc_2_1(partial_mat)
    kappa_part = compute_weighted_cohens_kappa(partial_mat[:, 0].tolist(), partial_mat[:, 1].tolist())
    alpha_part = compute_krippendorff_alpha(partial_mat)

    assert icc_part is not None and 0.5 < icc_part < 1.0
    assert kappa_part is not None and 0.5 < kappa_part < 1.0
    assert alpha_part is not None and 0.5 < alpha_part < 1.0

    # 3. Xử lý an toàn trường hợp thiếu dữ liệu (không crash)
    empty_res = compute_agreement_from_records([])
    assert empty_res["status"] == "NO_DATA"
    assert empty_res["overall_icc"] is None

    single_rater_res = compute_agreement_from_records(
        [
            {
                "run_id": "r1",
                "blind_code": "Sample #001",
                "rater_id": "rater_A",
                "layout_score": 4,
                "aesthetics_score": 4,
                "readability_score": 4,
                "completeness_score": 4,
                "average_rating": 4.0,
            }
        ]
    )
    assert single_rater_res["status"] == "INSUFFICIENT_RATERS"
    assert single_rater_res["total_raters"] == 1
    assert single_rater_res["overall_icc"] is None


def test_report_stats_four_tables_and_utf8_sig_export(tmp_path: Path):
    assert format_mean_sd([80.0, 90.0]) == "85.00 ± 7.07"
    assert format_mean_sd([95.0]) == "95.00 ± 0.00"
    assert format_mean_sd([]) == "N/A"

    db = _seed_sample_db(tmp_path)
    bundle = generate_all_report_tables(db_manager=db, experiment_id="exp_m15_demo")

    # Chỉ 6 lượt SUCCESS được nạp (loại bỏ PENDING và FAILED)
    assert bundle["success_run_count"] == 6
    assert len(bundle["master_dataset"]) == 6

    # Bảng 1: Kiểm tra đối sánh IDE (Cursor trung bình điểm tổng = (80+90)/2 = 85.00)
    t1 = bundle["table1_ide_comparison"]
    cur_total = t1[(t1["ide_key"] == "cursor") & (t1["Tiêu chí"] == "Điểm tổng hợp (/100)")].iloc[0]
    assert cur_total["N"] == 2
    assert cur_total["Mean"] == 85.0
    assert cur_total["Mean ± SD"] == "85.00 ± 7.07"

    # Bảng 2: Kiểm tra chênh lệch Delta = text_image - text_only
    t2 = bundle["table2_condition_comparison"]
    cur_delta_row = t2[(t2["ide_key"] == "cursor") & (t2["Tiêu chí"] == "Điểm tổng hợp (/100)")].iloc[0]
    assert cur_delta_row["Delta (text_image - text_only)"] == 10.0
    assert cur_delta_row["Chênh lệch Δ"] == "+10.00"

    cur_des_delta = t2[(t2["ide_key"] == "cursor") & (t2["Tiêu chí"] == "Design Similarity")].iloc[0]
    assert cur_des_delta["Delta (text_image - text_only)"] == 18.0

    # Bảng 3: Đủ 8 bài toán T01 -> T08
    t3 = bundle["table3_task_breakdown"]
    assert list(t3["Task ID"]) == [f"T0{i}" for i in range(1, 9)]
    t01_row = t3[t3["Task ID"] == "T01"].iloc[0]
    assert t01_row["Tổng N"] == 4

    # Bảng 4: Giải mã blind_code -> ide_name và độ đồng thuận ICC / Kappa / Alpha cao
    t4 = bundle["table4_human_ratings"]
    cur_hr = t4[t4["ide_key"] == "cursor"].iloc[0]
    assert cur_hr["Số lượt chấm (N)"] == 4
    assert cur_hr["Số mẫu đánh giá"] == 2

    agr = bundle["agreement_summary"]
    assert agr["status"] == "SUCCESS"
    assert agr["overall_icc"] is not None and agr["overall_icc"] > 0.80
    assert agr["overall_weighted_kappa"] is not None and agr["overall_weighted_kappa"] > 0.80
    assert agr["overall_krippendorff_alpha"] is not None and agr["overall_krippendorff_alpha"] > 0.80
    assert agr["agreement_level"] == "Rất tốt"

    # Xuất CSV UTF-8-SIG (có BOM EF BB BF cho Excel)
    out_dir = tmp_path / "reports_out"
    exp_res = export_research_reports(output_dir=out_dir, db_manager=db, experiment_id="exp_m15_demo")
    assert len(exp_res["exported_files"]) == 6
    for key, fpath in exp_res["exported_files"].items():
        p = Path(fpath)
        assert p.exists(), f"Thiếu file {key}"
        raw_bytes = p.read_bytes()
        assert raw_bytes.startswith(b"\xef\xbb\xbf"), f"File {p.name} thiếu UTF-8-SIG BOM cho Excel!"
        df_back = pd.read_csv(p, encoding="utf-8-sig")
        assert len(df_back) == exp_res["row_counts"][key]


def test_cli_export_report_command(tmp_path: Path, monkeypatch):
    """Kiểm thử lệnh CLI `export-report` qua Click CliRunner trên CSDL tạm."""
    db = _seed_sample_db(tmp_path)
    out_dir = tmp_path / "cli_reports"

    # Vá DBManager mặc định trong report_stats sang DB tạm để không chạm DB thật
    import scoring.report_stats as rs_mod

    orig_export = rs_mod.export_research_reports

    def _patched_export(output_dir, db_manager=None, experiment_id=None):
        return orig_export(output_dir=output_dir, db_manager=db, experiment_id=experiment_id)

    monkeypatch.setattr(rs_mod, "export_research_reports", _patched_export)

    runner = CliRunner()
    result = runner.invoke(
        main_cli.cli,
        ["export-report", "--output-dir", str(out_dir), "--experiment-id", "exp_m15_demo"],
    )
    assert result.exit_code == 0, result.output
    assert "XUẤT BÁO CÁO THỐNG KÊ NGHIÊN CỨU WEBGENBENCH" in result.output
    assert (out_dir / "table1_ide_comparison.csv").exists()
    assert (out_dir / "table2_condition_comparison.csv").exists()
    assert (out_dir / "table3_task_breakdown.csv").exists()
    assert (out_dir / "table4_human_ratings.csv").exists()
    assert (out_dir / "table4_inter_rater_agreement.csv").exists()
    assert (out_dir / "master_dataset.csv").exists()
