"""Factory creating concrete IDE adapters without exposing HTTP/Web layers."""

from typing import Optional

from common.config.loader import SettingsConfig
from engines.ide_automation.base_adapter import BaseIDEAdapter
from engines.ide_automation.cursor_adapter import CursorAdapter
from engines.ide_automation.vscode_adapter import VSCodeAdapter
from engines.ide_automation.windsurf_adapter import WindsurfAdapter

IDE_ADAPTER_REGISTRY = {
    "cursor": CursorAdapter,
    "windsurf": WindsurfAdapter,
    "vscode": VSCodeAdapter,
}


def create_ide_adapter(ide_name: str, settings: Optional[SettingsConfig] = None) -> BaseIDEAdapter:
    """Factory khởi tạo IDE Adapter tương ứng theo tên IDE."""
    key = ide_name.strip().lower()
    adapter_cls = IDE_ADAPTER_REGISTRY.get(key)
    if adapter_cls is None:
        supported = ", ".join(sorted(IDE_ADAPTER_REGISTRY.keys()))
        raise NotImplementedError(
            f"IDE '{ide_name}' chưa được hỗ trợ trong phiên bản hiện tại (Đã hỗ trợ: {supported})."
        )
    return adapter_cls(settings=settings) if settings is not None else adapter_cls()
