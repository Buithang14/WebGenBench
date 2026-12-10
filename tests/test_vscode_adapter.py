from pathlib import Path
import pytest

from automation.base_adapter import BaseIDEAdapter
from automation.vscode.vscode_adapter import VSCodeAdapter
from config.loader import load_settings, load_tools
from experiment.single_runner import create_ide_adapter


def test_vscode_adapter_inheritance_and_config():
    adapter = VSCodeAdapter()
    assert isinstance(adapter, BaseIDEAdapter)
    assert adapter.ide_name == "vscode"

    tools_cfg = load_tools()
    assert "vscode" in tools_cfg.tools
    vs_cfg = tools_cfg.tools["vscode"]
    assert vs_cfg.agent_name == "GitHub Copilot Agent"
    assert vs_cfg.shortcut == "ctrl+shift+i"
    assert vs_cfg.fixed_model
    assert adapter._copilot_shortcut == vs_cfg.shortcut


def test_create_ide_adapter_vscode():
    adapter = create_ide_adapter("vscode")
    assert isinstance(adapter, VSCodeAdapter)
    assert isinstance(adapter, BaseIDEAdapter)


def test_vscode_prepare_workspace(tmp_path: Path):
    adapter = VSCodeAdapter()
    test_ws = tmp_path / "vscode_workspace"
    test_ws.mkdir()

    (test_ws / ".gitkeep").touch()
    (test_ws / "index.html").write_text("<html></html>", encoding="utf-8")
    (test_ws / "assets").mkdir()
    (test_ws / "assets" / "app.css").write_text("body {}", encoding="utf-8")

    cleaned_ws = adapter.prepare_workspace(test_ws)
    assert cleaned_ws.exists()
    assert (cleaned_ws / ".gitkeep").exists()
    assert not (cleaned_ws / "index.html").exists()
    assert not (cleaned_ws / "assets").exists()


def test_vscode_resolve_executable_path():
    settings = load_settings()
    assert settings.executables.vscode

    adapter = VSCodeAdapter(settings=settings)
    try:
        path = adapter.resolve_executable_path()
        assert path.exists()
        assert path.name.lower() == "code.exe"
    except FileNotFoundError:
        pytest.skip("Visual Studio Code chưa được cài đặt trên máy hoặc đường dẫn không khả dụng.")

