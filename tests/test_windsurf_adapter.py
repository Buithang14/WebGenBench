from pathlib import Path
import pytest

from automation.base_adapter import BaseIDEAdapter
from automation.windsurf.windsurf_adapter import WindsurfAdapter
from config.loader import load_settings, load_tools
from experiment.single_runner import create_ide_adapter


def test_windsurf_adapter_inheritance_and_config():
    adapter = WindsurfAdapter()
    assert isinstance(adapter, BaseIDEAdapter)
    assert adapter.ide_name == "windsurf"

    tools_cfg = load_tools()
    assert "windsurf" in tools_cfg.tools
    ws_cfg = tools_cfg.tools["windsurf"]
    assert ws_cfg.agent_name == "Cascade"
    assert ws_cfg.shortcut == "ctrl+l"
    assert ws_cfg.fixed_model
    assert adapter._cascade_shortcut == ws_cfg.shortcut


def test_create_ide_adapter_factory():
    adapter = create_ide_adapter("windsurf")
    assert isinstance(adapter, WindsurfAdapter)
    assert isinstance(adapter, BaseIDEAdapter)


def test_windsurf_prepare_workspace(tmp_path: Path):
    adapter = WindsurfAdapter()
    test_ws = tmp_path / "windsurf_workspace"
    test_ws.mkdir()

    # Tạo file mẫu và .gitkeep
    (test_ws / ".gitkeep").touch()
    (test_ws / "index.html").write_text("<html></html>", encoding="utf-8")
    (test_ws / "nested_dir").mkdir()
    (test_ws / "nested_dir" / "app.js").write_text("console.log(1);", encoding="utf-8")

    cleaned_ws = adapter.prepare_workspace(test_ws)
    assert cleaned_ws.exists()
    assert (cleaned_ws / ".gitkeep").exists()
    assert not (cleaned_ws / "index.html").exists()
    assert not (cleaned_ws / "nested_dir").exists()


def test_windsurf_resolve_executable_path():
    settings = load_settings()
    assert settings.executables.windsurf

    adapter = WindsurfAdapter(settings=settings)
    try:
        path = adapter.resolve_executable_path()
        assert path.exists()
        assert path.suffix.lower() in (".exe", ".cmd", ".bat")
    except FileNotFoundError:
        pytest.skip("Windsurf chưa được cài đặt trên máy hoặc đường dẫn không khả dụng.")

