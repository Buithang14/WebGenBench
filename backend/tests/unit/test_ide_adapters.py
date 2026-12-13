"""Unit tests for Windows IDE Adapters, Clipboard Helper & Watchdog CompletionDetector."""

import threading
import time
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from common.config import load_settings, load_tools
from engines.ide_automation import (
    BaseIDEAdapter,
    CodeFileEventHandler,
    CompletionDetector,
    CursorAdapter,
    VSCodeAdapter,
    WindsurfAdapter,
    copy_image_to_clipboard,
    copy_text_to_clipboard,
    create_ide_adapter,
    get_text_from_clipboard,
    is_image_in_clipboard,
)


def test_copy_text_to_clipboard_vietnamese() -> None:
    test_text = "WebGenBench: Đăng nhập tài khoản với giao diện tiếng Việt UTF-8 chuẩn xác 100%!"
    assert copy_text_to_clipboard(test_text) is True
    assert get_text_from_clipboard() == test_text


def test_copy_image_to_clipboard(repo_root: Path) -> None:
    image_path = repo_root / "designs" / "T01_reference.png"
    assert image_path.exists()
    assert copy_image_to_clipboard(image_path) is True
    assert is_image_in_clipboard() is True


def test_copy_nonexistent_image(repo_root: Path) -> None:
    assert copy_image_to_clipboard(repo_root / "designs" / "nonexistent_image.png") is False


def test_code_file_event_handler_filtering(tmp_path: Path) -> None:
    handler = CodeFileEventHandler()
    assert handler._is_valid_code_file(str(tmp_path / "index.html")) is True
    assert handler._is_valid_code_file(str(tmp_path / "style.css")) is True
    assert handler._is_valid_code_file(str(tmp_path / ".gitkeep")) is False
    assert handler._is_valid_code_file(str(tmp_path / ".env")) is False
    assert handler._is_valid_code_file(str(tmp_path / ".cursorrules")) is False


def test_completion_detector_success_and_abort(tmp_path: Path) -> None:
    detector = CompletionDetector()
    mock_adapter = MagicMock(spec=BaseIDEAdapter)
    mock_adapter.ide_name = "cursor"
    mock_adapter.is_agent_busy.return_value = False

    def create_file_delayed() -> None:
        time.sleep(0.25)
        (tmp_path / "index.html").write_text("<h1>Test</h1>", encoding="utf-8")
        (tmp_path / "style.css").write_text("body {}", encoding="utf-8")

    t = threading.Thread(target=create_file_delayed)
    t.start()
    res = detector.wait_for_completion(
        adapter=mock_adapter,
        workspace_dir=tmp_path,
        timeout_seconds=5,
        quiet_period_seconds=1,
        poll_interval=0.2,
    )
    t.join()

    assert res["status"] == "SUCCESS"
    assert "index.html" in res["files_detected"]

    abort_ev = threading.Event()
    abort_ev.set()
    aborted = detector.wait_for_completion(
        adapter=mock_adapter,
        workspace_dir=tmp_path,
        timeout_seconds=5,
        quiet_period_seconds=1,
        poll_interval=0.1,
        stop_event=abort_ev,
    )
    assert aborted["status"] == "ABORTED"


def test_completion_detector_timeout(tmp_path: Path) -> None:
    detector = CompletionDetector()
    mock_adapter = MagicMock(spec=BaseIDEAdapter)
    mock_adapter.ide_name = "cursor"
    mock_adapter.is_agent_busy.return_value = False
    mock_adapter.capture_window_screenshot.return_value = True

    res = detector.wait_for_completion(
        adapter=mock_adapter,
        workspace_dir=tmp_path,
        timeout_seconds=1,
        quiet_period_seconds=1,
        poll_interval=0.2,
    )
    assert res["status"] == "TIMEOUT"
    assert res["files_detected"] == []
    mock_adapter.capture_window_screenshot.assert_called_once()


def test_all_adapters_inheritance_and_workspace_prepare(tmp_path: Path) -> None:
    tools_cfg = load_tools()
    for key, cls in [("cursor", CursorAdapter), ("windsurf", WindsurfAdapter), ("vscode", VSCodeAdapter)]:
        adapter = create_ide_adapter(key)
        assert isinstance(adapter, cls)
        assert isinstance(adapter, BaseIDEAdapter)
        assert adapter.ide_name == key
        assert key in tools_cfg.tools

        ws = tmp_path / f"ws_{key}"
        ws.mkdir()
        (ws / ".gitkeep").touch()
        (ws / "stale.html").write_text("old", encoding="utf-8")
        (ws / "nested").mkdir()
        (ws / "nested" / "app.js").write_text("x", encoding="utf-8")

        cleaned = adapter.prepare_workspace(ws)
        assert (cleaned / ".gitkeep").exists()
        assert not (cleaned / "stale.html").exists()
        assert not (cleaned / "nested").exists()

    settings = load_settings()
    for key, cls in [("cursor", CursorAdapter), ("windsurf", WindsurfAdapter), ("vscode", VSCodeAdapter)]:
        adapter = cls(settings=settings)
        try:
            exe = adapter.resolve_executable_path()
            assert exe.exists()
        except FileNotFoundError:
            pass
    assert pytest.raises(NotImplementedError, create_ide_adapter, "unknown_ide")
