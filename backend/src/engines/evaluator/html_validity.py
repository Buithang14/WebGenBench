"""Pure HTML validity evaluation functions and Metric wrapper."""

import re
from pathlib import Path
from typing import Any, List, Optional

from bs4 import BeautifulSoup

from engines.evaluator.base import BaseMetric, MetricResult


def evaluate_html_validity_content(raw_content: str) -> MetricResult:
    """Hàm thuần túy đánh giá tính hợp chuẩn W3C & thẻ ngữ nghĩa HTML5 từ chuỗi HTML."""
    issues: List[str] = []
    score = 0.0

    has_doctype = bool(re.search(r"<!DOCTYPE\s+html", raw_content, re.IGNORECASE))
    if has_doctype:
        score += 15.0
    else:
        issues.append("Thiếu khai báo chuẩn <!DOCTYPE html> ở đầu trang.")

    soup = BeautifulSoup(raw_content, "html.parser")

    html_tag = soup.find("html")
    has_lang = bool(html_tag and html_tag.get("lang"))
    if has_lang:
        score += 15.0
    else:
        issues.append("Thẻ <html> thiếu thuộc tính 'lang' chỉ định ngôn ngữ.")

    has_charset = bool(
        soup.find("meta", charset=True)
        or soup.find("meta", attrs={"http-equiv": re.compile("content-type", re.I)})
    )
    if has_charset:
        score += 15.0
    else:
        issues.append("Thiếu thẻ khai báo bảng mã <meta charset='UTF-8'>.")

    has_viewport = bool(soup.find("meta", attrs={"name": "viewport"}))
    if has_viewport:
        score += 15.0
    else:
        issues.append("Thiếu thẻ cấu hình hiển thị <meta name='viewport'>.")

    title_tag = soup.find("title")
    has_title = bool(title_tag and title_tag.text.strip())
    if has_title:
        score += 10.0
    else:
        issues.append("Thiếu hoặc để trống thẻ <title> tiêu đề trang.")

    all_ids = [el.get("id") for el in soup.find_all(id=True)]
    duplicate_ids = sorted({x for x in all_ids if all_ids.count(x) > 1})
    if not duplicate_ids:
        score += 15.0
    else:
        issues.append(f"Phát hiện các ID bị trùng lặp: {duplicate_ids}")

    semantic_tags = ["main", "section", "header", "footer", "article", "nav", "form"]
    found_semantic = [tag for tag in semantic_tags if soup.find(tag)]
    if len(found_semantic) >= 2:
        score += 15.0
    elif len(found_semantic) == 1:
        score += 7.5
        issues.append("Chỉ sử dụng 1 loại thẻ ngữ nghĩa HTML5, nên bổ sung thêm cấu trúc rõ ràng.")
    else:
        issues.append("Thiếu các thẻ ngữ nghĩa HTML5 chuẩn (<main>, <header>, <form>, <section>).")

    score = min(max(round(score, 2), 0.0), 100.0)
    return MetricResult(
        metric_name="html_validity",
        score=score,
        raw_value={
            "has_doctype": has_doctype,
            "has_lang": has_lang,
            "has_charset": has_charset,
            "has_viewport": has_viewport,
            "has_title": has_title,
            "duplicate_ids": duplicate_ids,
            "semantic_tags_found": found_semantic,
        },
        issues=issues,
    )


class HTMLValidityMetric(BaseMetric):
    def __init__(self):
        super().__init__(name="html_validity")

    def evaluate(self, run_dir: Path, task_meta: Optional[Any] = None) -> MetricResult:
        project_dir = run_dir / "project"
        html_file = project_dir / "index.html"
        if not html_file.exists():
            candidates = list(project_dir.glob("*.html"))
            if candidates:
                html_file = candidates[0]
            else:
                return MetricResult(
                    metric_name=self.name,
                    score=0.0,
                    raw_value={"error": "Missing HTML file"},
                    issues=["Không tìm thấy tệp HTML nào trong thư mục project."],
                )
        raw_content = html_file.read_text(encoding="utf-8", errors="ignore")
        return evaluate_html_validity_content(raw_content)
