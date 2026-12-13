"""Unit tests for pure evaluator functions, Metric classes & ArtifactCollector."""

import json
from pathlib import Path

from PIL import Image

from engines.evaluator import (
    AccessibilityMetric,
    ArtifactCollector,
    CodeQualityMetric,
    DesignSimilarityMetric,
    HTMLValidityMetric,
    ResponsiveMetric,
    RuntimeCleanlinessMetric,
    calculate_weighted_score,
    evaluate_accessibility_content,
    evaluate_code_quality_sources,
    evaluate_design_similarity_images,
    evaluate_html_validity_content,
    evaluate_responsive_data,
    evaluate_runtime_report_data,
)


def test_pure_evaluator_functions(tmp_path: Path) -> None:
    valid_html = """<!DOCTYPE html>
<html lang="vi">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Demo</title></head>
<body><main aria-label="Main"><h1>Chào mừng</h1><form><label for="u">User</label><input id="u" type="text" autocomplete="username" required><button type="submit">OK</button></form><img src="a.png" alt="Logo"></main></body>
</html>"""
    html_res = evaluate_html_validity_content(valid_html)
    assert html_res.score >= 90.0
    assert html_res.issues == []

    a11y_res = evaluate_accessibility_content(valid_html)
    assert a11y_res.score == 100.0

    css_text = "body { display: flex; } @media (max-width: 768px) { body { flex-direction: column; } }"
    resp_res = evaluate_responsive_data(
        css_text,
        {
            "dom_metrics": {
                "375": {"scrollWidth": 375, "clientWidth": 375, "has_horizontal_overflow": False},
                "768": {"scrollWidth": 768, "clientWidth": 768, "has_horizontal_overflow": False},
                "1440": {"scrollWidth": 1440, "clientWidth": 1440, "has_horizontal_overflow": False},
            }
        },
    )
    assert resp_res.score == 100.0

    cq_res = evaluate_code_quality_sources(
        has_html=True,
        has_css=True,
        has_js=True,
        html_content="<!DOCTYPE html><html><body><button id='b'>Click</button></body></html>",
        css_content=":root { --primary: blue; } body { color: var(--primary); }",
        js_content="document.getElementById('b').addEventListener('click', (e) => { if (!e.target.value || e.target.value.length < 3) return; });",
    )
    assert cq_res.score >= 95.0
    assert cq_res.raw_value["inline_styles_count"] == 0

    clean_rt = evaluate_runtime_report_data(
        {"runtime_errors": {"page_errors": [], "console_errors": [], "failed_requests": [], "console_warnings": []}}
    )
    assert clean_rt.score == 100.0

    err_rt = evaluate_runtime_report_data(
        {
            "runtime_errors": {
                "page_errors": ["ReferenceError"],
                "console_errors": ["404"],
                "failed_requests": [],
                "console_warnings": ["Warn"],
            }
        }
    )
    assert err_rt.score == 50.0
    assert len(err_rt.issues) == 3

    img = Image.new("RGB", (640, 480), color=(240, 240, 240))
    ref_p = tmp_path / "ref.png"
    gen_p = tmp_path / "gen.png"
    img.save(ref_p)
    img.save(gen_p)
    sim_res = evaluate_design_similarity_images(ref_p, gen_p)
    assert sim_res.score >= 95.0

    weighted = calculate_weighted_score(
        {"html_validity": 100.0, "accessibility": 80.0},
        {"html_validity": 0.4, "accessibility": 0.6},
    )
    assert weighted["weighted_total_score"] == 88.0


def test_metric_classes_and_collector(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / ".gitkeep").write_text("", encoding="utf-8")
    (workspace / "index.html").write_text(
        "<!DOCTYPE html><html lang='vi'><head><meta charset='UTF-8'><meta name='viewport' content='width=device-width'><title>T</title></head><body><main aria-label='Main'><h1>Hi</h1></main></body></html>",
        encoding="utf-8",
    )
    (workspace / "style.css").write_text(":root { --bg: #fff; } body { display: grid; background: var(--bg); }", encoding="utf-8")
    (workspace / "script.js").write_text("document.addEventListener('DOMContentLoaded', () => { const ok = true; });", encoding="utf-8")

    collector = ArtifactCollector(base_output_dir=tmp_path / "outputs")
    run_dir = collector.collect_run_artifacts(
        run_id="run_test_001",
        workspace_dir=workspace,
        metadata={"ide": "cursor", "task_id": "T01", "condition": "text_only", "status": "SUCCESS"},
    )
    assert (run_dir / "project" / "index.html").exists()
    assert not (run_dir / "project" / ".gitkeep").exists()

    saved_meta = json.loads((run_dir / "run_metadata.json").read_text(encoding="utf-8"))
    assert saved_meta["total_loc"] > 0
    assert len(saved_meta["sha256_hash"]) == 64

    shots_dir = run_dir / "screenshots"
    shots_dir.mkdir(parents=True)
    img = Image.new("RGB", (1440, 900), color=(245, 245, 245))
    img.save(shots_dir / "viewport_1440px.png")
    (run_dir / "render_report.json").write_text(
        json.dumps(
            {
                "dom_metrics": {"1440": {"scrollWidth": 1440, "clientWidth": 1440, "has_horizontal_overflow": False}},
                "runtime_errors": {"page_errors": [], "console_errors": [], "failed_requests": [], "console_warnings": []},
            }
        ),
        encoding="utf-8",
    )
    designs_dir = tmp_path / "designs"
    designs_dir.mkdir()
    img.save(designs_dir / "TTEST_reference.png")

    assert HTMLValidityMetric().evaluate(run_dir).score >= 90.0
    assert AccessibilityMetric().evaluate(run_dir).score >= 90.0
    assert ResponsiveMetric().evaluate(run_dir).score >= 60.0
    assert CodeQualityMetric().evaluate(run_dir).score >= 90.0
    assert RuntimeCleanlinessMetric().evaluate(run_dir).score == 100.0
    assert DesignSimilarityMetric(designs_dir=designs_dir).evaluate(run_dir, task_meta={"task_id": "TTEST"}).score >= 95.0
