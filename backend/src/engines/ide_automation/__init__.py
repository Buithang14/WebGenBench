"""IDE Automation engine package."""

from engines.ide_automation.base_adapter import BaseIDEAdapter, ensure_interactive_desktop
from engines.ide_automation.clipboard_helper import (
    copy_image_to_clipboard,
    copy_text_to_clipboard,
    get_text_from_clipboard,
    is_image_in_clipboard,
)
from engines.ide_automation.completion_detector import CodeFileEventHandler, CompletionDetector
from engines.ide_automation.cursor_adapter import CursorAdapter
from engines.ide_automation.factory import IDE_ADAPTER_REGISTRY, create_ide_adapter
from engines.ide_automation.vscode_adapter import VSCodeAdapter
from engines.ide_automation.windsurf_adapter import WindsurfAdapter

__all__ = [
    "BaseIDEAdapter",
    "CodeFileEventHandler",
    "CompletionDetector",
    "CursorAdapter",
    "IDE_ADAPTER_REGISTRY",
    "VSCodeAdapter",
    "WindsurfAdapter",
    "copy_image_to_clipboard",
    "copy_text_to_clipboard",
    "create_ide_adapter",
    "ensure_interactive_desktop",
    "get_text_from_clipboard",
    "is_image_in_clipboard",
]
