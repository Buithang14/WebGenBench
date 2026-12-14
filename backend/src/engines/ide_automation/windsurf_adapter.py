import os
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from typing import Optional, List, Tuple, Any

import pywinauto
import win32api
import win32con
import win32gui
from PIL import Image, ImageChops, ImageStat

from engines.ide_automation.base_adapter import BaseIDEAdapter, ensure_interactive_desktop
from engines.ide_automation.clipboard_helper import copy_text_to_clipboard, copy_image_to_clipboard
from common.config.loader import SettingsConfig, ToolsConfig, load_tools
from common.config.paths import LOGS_DIR
from common.logging import logger


class WindsurfAdapter(BaseIDEAdapter):
    """IDE Adapter chuyên trách điều khiển Windsurf IDE (Cascade Agent) qua GUI Automation.

    Hỗ trợ cả tên gói cài đặt truyền thống (Windsurf.exe) và phiên bản Windsurf/Devin Desktop
    (Devin.exe - windsurfVersion 3.x tích hợp Cascade Agent).
    """

    # Bảng ánh xạ tên phím trong config/tools.yaml -> (VK code, ký tự pywinauto)
    _MODIFIER_VK = {
        "ctrl": (win32con.VK_CONTROL, "^"),
        "control": (win32con.VK_CONTROL, "^"),
        "shift": (win32con.VK_SHIFT, "+"),
        "alt": (win32con.VK_MENU, "%"),
    }

    def __init__(
        self,
        settings: Optional[SettingsConfig] = None,
        tools_config: Optional[ToolsConfig] = None,
    ):
        super().__init__(ide_name="windsurf", settings=settings)
        self.tools_config = tools_config or load_tools()
        self.tool_meta = self.tools_config.tools.get("windsurf")
        self._cascade_shortcut = (
            self.tool_meta.shortcut if self.tool_meta and self.tool_meta.shortcut else "ctrl+l"
        )
        self._fixed_model = (
            self.tool_meta.fixed_model if self.tool_meta and self.tool_meta.fixed_model else "SWE-1.6 Slow"
        )
        self._known_window_titles = ("windsurf", "devin")
        self._watcher_stop_event = threading.Event()
        self._watcher_thread: Optional[threading.Thread] = None

    # ------------------------------------------------------------------
    # 1. Dò tìm đường dẫn thực thi Windsurf / Devin Desktop
    # ------------------------------------------------------------------
    def resolve_executable_path(self) -> Path:
        r"""Dò tìm đường dẫn file thực thi Windsurf trên Windows.

        Thứ tự ưu tiên:
        1. Đường dẫn trong config/settings.yaml (executables.windsurf)
        2. Vị trí cài đặt cục bộ phổ biến (%LOCALAPPDATA%\Programs\windsurf\Windsurf.exe, ...)
        3. Shortcut (.lnk) trong Desktop và Start Menu
        4. %ProgramFiles%, %ProgramFiles(x86)% và các ổ đĩa phổ biến (D:, E:)
        5. Lệnh trong PATH (shutil.which('windsurf'), shutil.which('devin-desktop'))
        """
        candidate_paths: List[Path] = []

        # 1. Từ file cấu hình settings.yaml
        if self.settings and self.settings.executables.windsurf:
            raw_path = self.settings.executables.windsurf
            expanded = os.path.expandvars(raw_path)
            candidate_paths.append(Path(expanded))

        # 2. Lệnh trong PATH
        for cli_name in ("windsurf", "devin-desktop", "devin"):
            which_path = shutil.which(cli_name)
            if which_path:
                p = Path(which_path)
                # Nếu là file .cmd trong thư mục bin/, kiểm tra file .exe ở thư mục cha
                if p.suffix.lower() in (".cmd", ".bat") and p.parent.name.lower() == "bin":
                    for exe_name in ("Windsurf.exe", "Devin.exe"):
                        parent_exe = p.parent.parent / exe_name
                        if parent_exe.is_file():
                            candidate_paths.append(parent_exe)
                candidate_paths.append(p)

        # 3. Local AppData thông dụng
        local_app_data = os.environ.get("LOCALAPPDATA", "")
        if local_app_data:
            lad = Path(local_app_data)
            candidate_paths.extend([
                lad / "Programs" / "windsurf" / "Windsurf.exe",
                lad / "Programs" / "Windsurf" / "Windsurf.exe",
                lad / "Programs" / "devin" / "Devin.exe",
                lad / "Programs" / "Devin" / "Devin.exe",
            ])

        # 4. Program Files & các ổ đĩa cài đặt phổ biến
        for env_var in ("ProgramFiles", "ProgramFiles(x86)"):
            base = os.environ.get(env_var, "")
            if base:
                bp = Path(base)
                candidate_paths.extend([
                    bp / "Windsurf" / "Windsurf.exe",
                    bp / "Devin" / "Devin.exe",
                ])

        for drive_path in (
            Path(r"D:\Windsurf\Windsurf.exe"),
            Path(r"E:\Windsurf\Windsurf.exe"),
            Path(r"E:\kì 2 năm 4\NCKH\Devin\Devin\Devin.exe"),
        ):
            candidate_paths.append(drive_path)

        # 5. Shortcut trong Desktop và Start Menu
        shortcut_dirs = [
            Path(os.environ.get("USERPROFILE", "")) / "Desktop",
            Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
            Path(os.environ.get("ProgramData", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
        ]
        for s_dir in shortcut_dirs:
            if s_dir.is_dir():
                for pattern in ("*windsurf*.lnk", "*devin*.lnk"):
                    for lnk in s_dir.rglob(pattern):
                        try:
                            import win32com.client
                            shell = win32com.client.Dispatch("WScript.Shell")
                            shortcut = shell.CreateShortcut(str(lnk))
                            target = shortcut.TargetPath or ""
                            if target.lower().endswith(("windsurf.exe", "devin.exe")):
                                candidate_paths.append(Path(target))
                        except Exception:
                            pass

        # Kiểm tra thực tế đường dẫn tồn tại (loại trùng lặp giữ nguyên thứ tự ưu tiên)
        seen = set()
        unique_candidates: List[Path] = []
        for path in candidate_paths:
            key = str(path).lower()
            if key not in seen:
                seen.add(key)
                unique_candidates.append(path)

        for path in unique_candidates:
            try:
                if path and path.is_file():
                    self.executable_path = path.resolve()
                    logger.info(f"Đã tìm thấy Windsurf IDE tại: {self.executable_path}")
                    return self.executable_path
            except Exception:
                continue

        searched_locations = "\n - " + "\n - ".join(str(p) for p in unique_candidates)
        raise FileNotFoundError(
            f"Không tìm thấy file thực thi Windsurf (Windsurf.exe / Devin.exe) trên máy tính Windows. "
            f"Đã tìm tại:{searched_locations}"
        )

    # ------------------------------------------------------------------
    # 2. Khởi chạy IDE
    # ------------------------------------------------------------------
    def launch_ide(self, workspace_dir: Path) -> bool:
        """Khởi chạy Windsurf mở trực tiếp thư mục workspace_dir với các cờ Electron chuẩn."""
        ensure_interactive_desktop()
        exe = self.resolve_executable_path()
        resolved_workspace = Path(workspace_dir).resolve()
        resolved_workspace.mkdir(parents=True, exist_ok=True)

        cmd = [
            str(exe),
            "--new-window",
            "--disable-workspace-trust",
            "--disable-updates",
            "--force-renderer-accessibility",
            str(resolved_workspace),
        ]

        # Dọn sạch biến môi trường Electron để mở ở chế độ GUI app đầy đủ
        clean_env = os.environ.copy()
        clean_env.pop("ELECTRON_RUN_AS_NODE", None)
        clean_env.pop("VSCODE_DEV", None)

        startupinfo = subprocess.STARTUPINFO()
        startupinfo.lpDesktop = r"WinSta0\Default"

        cwd = str(exe.parent)
        logger.info(f"Đang khởi chạy Windsurf: {' '.join(cmd)}")
        try:
            self.process = subprocess.Popen(
                cmd,
                cwd=cwd,
                env=clean_env,
                startupinfo=startupinfo,
            )
            self.workspace_dir = resolved_workspace
            logger.info(f"Đã kích hoạt tiến trình Windsurf (PID: {self.process.pid})")
            return True
        except Exception as e:
            logger.error(f"Khởi chạy Windsurf thất bại: {e}")
            return False

    # ------------------------------------------------------------------
    # 3. Kết nối cửa sổ & Focus / Maximize
    # ------------------------------------------------------------------
    def _is_windsurf_title(self, title: str) -> bool:
        low = title.lower()
        return any(k in low for k in self._known_window_titles)

    def connect_window(self, timeout: int = 25) -> bool:
        """Tìm và kết nối tới cửa sổ chính của Windsurf đang mở workspace_dir."""
        ensure_interactive_desktop()
        logger.info(f"Đang dò tìm cửa sổ Windsurf IDE (timeout={timeout}s)...")
        start_time = time.time()
        folder_name = self.workspace_dir.name if self.workspace_dir else "current_run"
        best_window = None

        while time.time() - start_time < timeout:
            ensure_interactive_desktop()

            # 1. Quét qua win32gui EnumWindows (nhanh và ổn định cho cửa sổ Electron)
            try:
                hwnds: List[int] = []
                win32gui.EnumWindows(lambda h, extra: (hwnds.append(h), True)[1], None)
                for h in hwnds:
                    try:
                        if not win32gui.IsWindowVisible(h):
                            continue
                        title = win32gui.GetWindowText(h) or ""
                        cls = win32gui.GetClassName(h) or ""
                        if "chrome_widgetwin" not in cls.lower():
                            continue
                        rect = win32gui.GetWindowRect(h)
                        if (rect[2] - rect[0]) <= 600 or (rect[3] - rect[1]) <= 400:
                            continue

                        low_title = title.lower()
                        # Ưu tiên tuyệt đối: chứa tên thư mục workspace VÀ tên Windsurf/Devin
                        if folder_name.lower() in low_title and self._is_windsurf_title(title):
                            app = pywinauto.Application(backend="uia").connect(handle=h)
                            self.window = app.window(handle=h)
                            logger.info(
                                f"Đã kết nối thành công tới cửa sổ Windsurf: '{title}' (HWND: {h})"
                            )
                            return True

                        # Ưu tiên 2: chứa tên thư mục workspace và không phải Cursor/Antigravity/VS Code
                        if (
                            folder_name.lower() in low_title
                            and "cursor" not in low_title
                            and "antigravity" not in low_title
                            and "visual studio code" not in low_title
                        ):
                            app = pywinauto.Application(backend="uia").connect(handle=h)
                            self.window = app.window(handle=h)
                            logger.info(
                                f"Đã kết nối thành công tới cửa sổ workspace '{title}' (HWND: {h})"
                            )
                            return True

                        # Dự phòng: cửa sổ có tiêu đề Windsurf/Devin
                        if self._is_windsurf_title(title) and best_window is None:
                            app = pywinauto.Application(backend="uia").connect(handle=h)
                            best_window = app.window(handle=h)
                    except Exception:
                        continue
            except Exception as e:
                logger.debug(f"Đang quét cửa sổ qua win32gui... ({e})")

            # 2. Fallback qua pywinauto Desktop (UIA)
            try:
                desktop = pywinauto.Desktop(backend="uia")
                for win in desktop.windows():
                    try:
                        if not win.is_visible():
                            continue
                        title = win.window_text() or ""
                        rect = win.rectangle()
                        if rect.width() <= 600 or rect.height() <= 400:
                            continue
                        low_title = title.lower()
                        if folder_name.lower() in low_title and self._is_windsurf_title(title):
                            self.window = win
                            logger.info(
                                f"Đã kết nối tới cửa sổ Windsurf qua UIA: '{title}' (Handle: {win.handle})"
                            )
                            return True
                        elif self._is_windsurf_title(title) and best_window is None:
                            best_window = win
                    except Exception:
                        continue
            except Exception as e:
                logger.debug(f"Đang quét cửa sổ qua Desktop UIA... ({e})")

            time.sleep(1.0)

        if best_window is not None:
            self.window = best_window
            logger.info(
                f"Đã kết nối tới cửa sổ Windsurf (dự phòng): '{best_window.window_text()}' "
                f"(Handle: {best_window.handle})"
            )
            return True

        logger.error(f"Hết thời gian {timeout}s: Không tìm thấy cửa sổ Windsurf.")
        return False

    def focus_and_maximize(self) -> bool:
        """Khôi phục, đưa cửa sổ Windsurf lên tiền cảnh, phóng to, chụp ảnh và xuất cây UI."""
        ensure_interactive_desktop()
        if self.window is None:
            logger.error("Chưa kết nối tới cửa sổ Windsurf nào để focus!")
            return False

        try:
            hwnd = self.window.handle
            try:
                if win32gui.IsIconic(hwnd):
                    win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                self.window.restore()
            except Exception:
                pass

            try:
                win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)
            except Exception:
                pass

            try:
                self.window.set_focus()
            except Exception:
                try:
                    win32gui.SetForegroundWindow(hwnd)
                except Exception:
                    pass

            try:
                self.window.maximize()
            except Exception as e:
                logger.debug(f"Maximize qua UIA không khả dụng ({e}), đã dùng Win32 SW_MAXIMIZE.")

            # Chờ Electron và các extension (Cascade/Devin) hoàn tất kích hoạt và render
            time.sleep(5.0)

            log_dir = LOGS_DIR
            screenshot_path = log_dir / "windsurf_launched.png"
            self.capture_window_screenshot(screenshot_path)

            tree_path = log_dir / "windsurf_ui_tree.txt"
            self.dump_ui_tree(tree_path, max_depth=4)

            logger.info("Đã focus, phóng to cửa sổ Windsurf, chụp ảnh xác nhận và xuất cây UI.")
            return True
        except Exception as e:
            logger.error(f"Lỗi khi focus/maximize cửa sổ Windsurf: {e}")
            return False

    # ------------------------------------------------------------------
    # 4. Tiện ích nhập phím / chuột & dò UIA bên trong Electron
    # ------------------------------------------------------------------
    def _get_target_render_hwnd(self) -> int:
        """Tìm child window Chrome_RenderWidgetHostHWND nhận input của Windsurf."""
        h = self.window.handle
        children: List[int] = []
        try:
            win32gui.EnumChildWindows(h, lambda hwnd, extra: (children.append(hwnd), True)[1], None)
            for c in children:
                if "renderwidget" in win32gui.GetClassName(c).lower():
                    return c
        except Exception:
            pass
        return h

    def _send_hotkey(self, shortcut: str) -> None:
        """Gửi tổ hợp phím đọc từ cấu hình (ví dụ: 'ctrl+l', 'ctrl+shift+i', 'ctrl+v')."""
        parts = [p.strip().lower() for p in shortcut.split("+") if p.strip()]
        if not parts:
            return

        modifiers: List[int] = []
        main_vk: Optional[int] = None

        special_vks = {
            "enter": win32con.VK_RETURN,
            "return": win32con.VK_RETURN,
            "esc": win32con.VK_ESCAPE,
            "escape": win32con.VK_ESCAPE,
            "tab": win32con.VK_TAB,
            "backspace": win32con.VK_BACK,
            "delete": win32con.VK_DELETE,
            "space": win32con.VK_SPACE,
        }

        for part in parts:
            if part in self._MODIFIER_VK:
                modifiers.append(self._MODIFIER_VK[part][0])
            elif part in special_vks:
                main_vk = special_vks[part]
            elif len(part) == 1:
                main_vk = ord(part.upper())

        if main_vk is None:
            return

        try:
            for mod in modifiers:
                scan = win32api.MapVirtualKey(mod, 0)
                win32api.keybd_event(mod, scan, 0, 0)
                time.sleep(0.03)

            scan_main = win32api.MapVirtualKey(main_vk, 0)
            win32api.keybd_event(main_vk, scan_main, 0, 0)
            time.sleep(0.05)
            win32api.keybd_event(main_vk, scan_main, win32con.KEYEVENTF_KEYUP, 0)
            time.sleep(0.03)

            for mod in reversed(modifiers):
                scan = win32api.MapVirtualKey(mod, 0)
                win32api.keybd_event(mod, scan, win32con.KEYEVENTF_KEYUP, 0)
                time.sleep(0.02)
        except Exception as e:
            logger.debug(f"keybd_event cho '{shortcut}' lỗi ({e}), fallback pywinauto type_keys...")
            try:
                pyw_keys = ""
                for part in parts:
                    if part in self._MODIFIER_VK:
                        pyw_keys += self._MODIFIER_VK[part][1]
                    elif part in ("enter", "return"):
                        pyw_keys += "{ENTER}"
                    elif len(part) == 1:
                        pyw_keys += part
                if pyw_keys and self.window is not None:
                    self.window.type_keys(pyw_keys)
            except Exception:
                pass

    def _click_client_coord(self, rel_x: int, rel_y: int) -> None:
        """Click chuột trái thật tại tọa độ tương đối trong cửa sổ Windsurf (hỗ trợ cả Webview/iframe)."""
        hwnd = self.window.handle
        try:
            rect = win32gui.GetWindowRect(hwnd)
            abs_x = rect[0] + rel_x
            abs_y = rect[1] + rel_y
            win32api.SetCursorPos((abs_x, abs_y))
            time.sleep(0.05)
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
            time.sleep(0.05)
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
            return
        except Exception:
            pass

        target_hwnd = self._get_target_render_hwnd()
        lparam = (rel_y << 16) | (rel_x & 0xFFFF)
        win32gui.PostMessage(target_hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, lparam)
        time.sleep(0.05)
        win32gui.PostMessage(target_hwnd, win32con.WM_LBUTTONUP, 0, lparam)

    def _find_uia_elements(
        self,
        control_types: Optional[Tuple[str, ...]] = None,
        name_keywords: Optional[Tuple[str, ...]] = None,
        max_nodes: int = 800,
    ) -> List[Any]:
        """Tìm phần tử UIA trong cửa sổ Windsurf theo ControlType và từ khóa tên."""
        results: List[Any] = []
        if self.window is None:
            return results

        visited = [0]

        def _walk(node: Any, depth: int) -> None:
            if visited[0] >= max_nodes or depth > 14:
                return
            visited[0] += 1
            try:
                info = node.element_info
                c_type = info.control_type or ""
                name = (info.name or "").strip()
                low_name = name.lower()

                type_ok = (control_types is None) or (c_type in control_types)
                name_ok = (name_keywords is None) or any(kw in low_name for kw in name_keywords)

                if type_ok and name_ok:
                    results.append(node)

                for child in node.children():
                    _walk(child, depth + 1)
            except Exception:
                return

        try:
            _walk(self.window, 0)
        except Exception:
            pass
        return results

    def _is_cloud_session_mode(self) -> bool:
        """Phát hiện Windsurf/Devin Desktop đang ở chế độ Cloud thay vì Local workspace."""
        tmp_path: Optional[Path] = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
                tmp_path = Path(tf.name)
            self.capture_window_screenshot(tmp_path)
            with Image.open(tmp_path) as img:
                rgb = img.convert("RGB")
                iw, ih = rgb.size
                # 1. Dấu hiệu rõ nhất ở bản Devin Desktop: banner xanh "Explore plans" hoặc card Cloud ở giữa panel phải
                banner_crop = rgb.crop((int(iw * 0.90), int(ih * 0.62), int(iw * 0.98), int(ih * 0.74)))
                banner_pixels = list(banner_crop.getdata())
                has_blue_explore = sum(
                    1 for (r, g, b) in banner_pixels[::8] if b > 170 and b > r + 60
                ) > 15

                # 2. Ở chế độ Cloud, vùng chân khung nhập bên phải nút Cloud (x: 87%..98%, y: 90%..93.5%) hoàn toàn trống
                footer_crop = rgb.crop((int(iw * 0.87), int(ih * 0.90), int(iw * 0.98), int(ih * 0.935)))
                footer_stat = ImageStat.Stat(footer_crop)
                footer_std = sum(footer_stat.stddev) / max(len(footer_stat.stddev), 1)

                # 3. Vùng mô tả Cloud giữa panel phải (x: 82%..97%, y: 42%..59%) có card viền sáng
                card_crop = rgb.crop((int(iw * 0.82), int(ih * 0.42), int(iw * 0.97), int(ih * 0.59)))
                card_stat = ImageStat.Stat(card_crop)
                card_std = sum(card_stat.stddev) / max(len(card_stat.stddev), 1)

                is_cloud = footer_std < 3.5 and card_std > 12.0
                logger.debug(
                    f"Windsurf mode check: has_blue_explore={has_blue_explore}, "
                    f"footer_std={footer_std:.2f}, card_std={card_std:.2f} -> is_cloud={is_cloud}"
                )
                return is_cloud
        except Exception:
            return False
        finally:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)

    def _ensure_write_mode(self) -> None:
        """Đảm bảo Cascade đang ở chế độ Write/Code & Local Workspace (tự động tạo/sửa file)."""
        # 1. Nếu là Windsurf/Devin Desktop đang ở Cloud Session -> chuyển sang Local Session
        try:
            if self._is_cloud_session_mode():
                hwnd = self.window.handle
                rect = win32gui.GetWindowRect(hwnd)
                w = max(rect[2] - rect[0], 1)
                h = max(rect[3] - rect[1], 1)
                logger.info("Phát hiện Cascade đang ở chế độ Cloud Session -> chuyển sang Devin Local (Write/Code)...")
                # Bấm nút selector Cloud/Local ở góc dưới trái panel Cascade (x≈83.5%, y≈91.5%)
                self._click_client_coord(int(w * 0.835), int(h * 0.915))
                time.sleep(0.7)
                # Chọn mục 'Local' trong menu xổ lên (x≈86%, y≈87.0%)
                self._click_client_coord(int(w * 0.860), int(h * 0.870))
                time.sleep(1.0)
        except Exception as e:
            logger.debug(f"Không thể chuyển chế độ Cloud -> Local: {e}")

        # 2. Kiểm tra qua UIA nếu là bản Windsurf có nút chuyển đổi Chat / Write / Code
        try:
            buttons = self._find_uia_elements(
                control_types=("Button", "RadioButton", "TabItem", "MenuItem"),
                name_keywords=("chat", "write", "code", "agent"),
                max_nodes=600,
            )
            win_rect = win32gui.GetWindowRect(self.window.handle)
            win_w = max(win_rect[2] - win_rect[0], 1)

            for btn in buttons:
                try:
                    name = (btn.element_info.name or "").strip().lower()
                    rect = btn.rectangle()
                    if rect.left < win_rect[0] + int(win_w * 0.50):
                        continue
                    if name in ("write", "code", "agent", "switch to write", "write mode"):
                        try:
                            if btn.iface_toggle.CurrentToggleState == 0:
                                btn.click_input()
                                logger.info(f"Đã chuyển Cascade sang chế độ Write/Code ('{name}').")
                                time.sleep(0.3)
                                return
                        except Exception:
                            pass
                    elif name == "chat":
                        try:
                            if btn.iface_toggle.CurrentToggleState == 1:
                                btn.click_input()
                                logger.info("Phát hiện Cascade đang ở chế độ Chat, đã chuyển sang chế độ Write.")
                                time.sleep(0.3)
                                return
                        except Exception:
                            pass
                except Exception:
                    continue
        except Exception as e:
            logger.debug(f"Không kiểm tra được chế độ Write/Chat qua UIA: {e}")

    def _is_cascade_panel_open(self) -> bool:
        """Kiểm tra trực quan xem khung Cascade/Devin bên phải đã mở hay chưa."""
        tmp_path: Optional[Path] = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
                tmp_path = Path(tf.name)
            self.capture_window_screenshot(tmp_path)
            with Image.open(tmp_path) as img:
                rgb = img.convert("RGB")
                w, h = rgb.size
                # Kiểm tra vùng header tab của panel phải (x: 81%..96%, y: 55..95px)
                y1 = min(int(h * 0.055), h - 10)
                y2 = min(int(h * 0.095), h)
                header_crop = rgb.crop((int(w * 0.81), y1, int(w * 0.96), y2))
                stat = ImageStat.Stat(header_crop)
                avg_std = sum(stat.stddev) / max(len(stat.stddev), 1)
                logger.debug(f"Windsurf Cascade header visual stddev = {avg_std:.2f}")
                return avg_std > 6.0
        except Exception:
            return False
        finally:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)

    def _dismiss_notifications_if_any(self) -> None:
        """Đóng thông báo nổi (ví dụ: Git parent repo toast) ở góc dưới phải để không che ô nhập Cascade."""
        try:
            hwnd = self.window.handle
            rect = win32gui.GetWindowRect(hwnd)
            w = max(rect[2] - rect[0], 1)
            h = max(rect[3] - rect[1], 1)

            # Kiểm tra nhanh xem có hộp thông báo nổi (viền sáng/xanh) đè lên góc dưới phải không
            # Bấm nút chuông thông báo hoặc phím Escape khi focus ở vùng trống giữa editor
            self._click_client_coord(int(w * 0.50), int(h * 0.25))
            time.sleep(0.15)
            self._send_hotkey("escape")
            time.sleep(0.2)
            # Nếu vẫn còn toast Git ở góc dưới phải (nút 'X' ở x≈97.8%, y≈83.2%), kiểm tra màu nền để không bấm nhầm
            tmp_path: Optional[Path] = None
            try:
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
                    tmp_path = Path(tf.name)
                self.capture_window_screenshot(tmp_path)
                with Image.open(tmp_path) as img:
                    rgb = img.convert("RGB")
                    iw, ih = rgb.size
                    # Toast Git có viền xanh dương (#007fd4) ở cạnh trái x≈70.3%, y≈85%
                    sample_region = rgb.crop((int(iw * 0.70), int(ih * 0.81), int(iw * 0.74), int(ih * 0.86)))
                    pixels = list(sample_region.getdata())
                    has_blue_toast = any(b > 130 and b > r + 40 for (r, g, b) in pixels[::10])
                    if has_blue_toast:
                        logger.info("Phát hiện hộp thông báo nổi (Git toast) ở góc dưới phải, đang đóng...")
                        # Nút X đóng toast nằm ở x≈97.8%, y≈83.1%
                        self._click_client_coord(int(w * 0.978), int(h * 0.831))
                        time.sleep(0.35)
            finally:
                if tmp_path is not None:
                    tmp_path.unlink(missing_ok=True)
        except Exception as e:
            logger.debug(f"Bỏ qua kiểm tra toast notification: {e}")

    def _ensure_fixed_model(self) -> None:
        """Khóa cố định model theo config/tools.yaml (ví dụ SWE-1.6 Slow) để đồng nhất giữa text_only và text_image."""
        if not self._fixed_model or self.window is None:
            return
        if "swe-1.6" not in self._fixed_model.lower():
            return
        try:
            hwnd = self.window.handle
            rect = win32gui.GetWindowRect(hwnd)
            w = max(rect[2] - rect[0], 1)
            h = max(rect[3] - rect[1], 1)
            logger.info(f"Đang khóa cố định model Cascade theo cấu hình: '{self._fixed_model}'...")
            # Mở menu chọn model ở góc dưới phải khung nhập Cascade (x≈92.5%, y≈86.9%)
            self._click_client_coord(int(w * 0.925), int(h * 0.869))
            time.sleep(0.7)
            # Chọn cố định mục SWE-1.6 Slow (Recently Used: x≈85.0%, y≈55.6%)
            self._click_client_coord(int(w * 0.850), int(h * 0.556))
            time.sleep(0.5)
            # Đảm bảo đóng menu chọn model nếu vẫn còn mở (tránh che ô nhập Cascade)
            self._send_hotkey("escape")
            time.sleep(0.3)
        except Exception as e:
            logger.debug(f"Không thể chọn cố định model '{self._fixed_model}': {e}")

    # ------------------------------------------------------------------
    # 5. Mở panel Cascade & Focus ô nhập prompt
    # ------------------------------------------------------------------
    def open_agent_panel(self) -> bool:
        """Mở khung chat Cascade (theo phím tắt trong config/tools.yaml) và focus ô nhập liệu."""
        ensure_interactive_desktop()
        if self.window is None:
            logger.error("Chưa kết nối tới cửa sổ Windsurf để mở Cascade panel!")
            return False

        logger.info(
            f"Đang mở và kích hoạt panel Cascade (shortcut='{self._cascade_shortcut}')..."
        )
        try:
            hwnd = self.window.handle
            try:
                self.window.set_focus()
            except Exception:
                try:
                    win32gui.SetForegroundWindow(hwnd)
                except Exception:
                    pass
            time.sleep(0.4)

            rect = win32gui.GetWindowRect(hwnd)
            w = max(rect[2] - rect[0], 1)
            h_len = max(rect[3] - rect[1], 1)

            # 1. Đóng thông báo nổi nếu đang che góc dưới phải
            self._dismiss_notifications_if_any()

            # 2. Mở khung Cascade nếu chưa mở (dùng phím tắt từ config/tools.yaml, mặc định ctrl+l)
            if not self._is_cascade_panel_open():
                self._send_hotkey(self._cascade_shortcut)
                time.sleep(2.5)
                # Nếu chưa mở sau lần bấm đầu (do extension mới khởi động), thử bấm lại lần 2
                if not self._is_cascade_panel_open():
                    time.sleep(2.0)
                    self._send_hotkey(self._cascade_shortcut)
                    time.sleep(2.0)

            # Đóng lại toast nếu toast mới bật lên khi extension vừa xong
            self._dismiss_notifications_if_any()

            # 2.5. Mở phiên Cascade mới sạch sẽ (nhấn nút '+' ở góc trên phải panel Cascade: x≈93.4%, y≈7.7%)
            self._click_client_coord(int(w * 0.934), int(h_len * 0.077))
            time.sleep(0.8)

            # 3. Đảm bảo Cascade ở chế độ Write/Code & Local Workspace (tự động tạo/sửa file)
            self._ensure_write_mode()

            # 3.5. Khóa cố định model từ config/tools.yaml (vd: SWE-1.6 Slow hỗ trợ Vision cho cả text_only & text_image)
            self._ensure_fixed_model()

            # 4. Tìm trực tiếp ô nhập liệu (Edit / Document) của Cascade qua UIA
            cascade_input = None
            edits = self._find_uia_elements(
                control_types=("Edit", "Document"),
                max_nodes=800,
            )
            best_score = -1
            for el in edits:
                try:
                    erect = el.rectangle()
                    ew = erect.width()
                    eh = erect.height()
                    if ew < 120 or eh < 18:
                        continue
                    name = (el.element_info.name or "").strip().lower()
                    if eh > int(h_len * 0.55):
                        continue
                    if any(skip in name for skip in ("search", "find", "command palette", "filter", "address", "url", "location")):
                        continue
                    # Ô nhập Cascade luôn nằm ở góc dưới phải (không bao giờ ở thanh trên như Address bar)
                    if erect.left < rect[0] + int(w * 0.72) or erect.top < rect[1] + int(h_len * 0.55):
                        continue

                    score = 0
                    if erect.left >= rect[0] + int(w * 0.72):
                        score += 3
                    if any(kw in name for kw in ("cascade", "ask", "message", "prompt", "write", "chat", "type", "follow", "devin")):
                        score += 5
                    if erect.top >= rect[1] + int(h_len * 0.50):
                        score += 2

                    if score > best_score:
                        best_score = score
                        cascade_input = el
                except Exception:
                    continue

            if cascade_input is not None and best_score >= 3:
                try:
                    erect = cascade_input.rectangle()
                    cx = (erect.left + erect.right) // 2 - rect[0]
                    cy = (erect.top + erect.bottom) // 2 - rect[1]
                    self._click_client_coord(cx, cy)
                    try:
                        cascade_input.set_focus()
                    except Exception:
                        pass
                    logger.info(
                        f"Đã định vị và focus ô nhập Cascade qua UIA "
                        f"(name='{cascade_input.element_info.name}', pos=({cx},{cy}))."
                    )
                    time.sleep(0.3)
                    return True
                except Exception as e:
                    logger.debug(f"Focus ô nhập Cascade qua UIA thất bại ({e}), dùng fallback tọa độ.")

            # 5. Fallback: Click trực tiếp vào ô nhập liệu Cascade ở khung dưới bên phải (x≈89%, y≈82%)
            rel_x = int(w * 0.89)
            rel_y = int(h_len * 0.82)
            self._click_client_coord(rel_x, rel_y)
            time.sleep(0.5)
            logger.info(f"Đã kích hoạt ô nhập Cascade tại tọa độ ({rel_x}, {rel_y}).")
            return True
        except Exception as e:
            logger.error(f"Lỗi khi mở Cascade panel: {e}")
            return False

    # ------------------------------------------------------------------
    # 6. Nạp Prompt (text_only / text_image) và nhấn gửi
    # ------------------------------------------------------------------
    def submit_prompt(self, prompt_text: str, image_path: Optional[Path] = None) -> bool:
        """Dọn sạch ô nhập Cascade, đính kèm ảnh (nếu có), dán prompt UTF-8 và gửi lệnh."""
        ensure_interactive_desktop()
        if self.window is None:
            logger.error("Chưa kết nối tới cửa sổ Windsurf để submit prompt!")
            return False

        log_dir = LOGS_DIR
        hwnd = self.window.handle
        target_hwnd = self._get_target_render_hwnd()

        # 1. Focus vào ô nhập Cascade
        if not self.open_agent_panel():
            logger.error("Không thể focus vào ô nhập Cascade.")
            return False

        time.sleep(0.4)

        # 2. Dọn sạch nội dung cũ trong ô nhập (Ctrl+A -> Backspace 2 lần để xóa cả chip ảnh cũ nếu có)
        self._send_hotkey("ctrl+a")
        time.sleep(0.1)
        self._send_hotkey("backspace")
        time.sleep(0.1)
        self._send_hotkey("backspace")
        time.sleep(0.2)

        # 3. Điều kiện text_image: Nạp ảnh tham chiếu (CF_DIB) và dán vào Cascade
        if image_path is not None and Path(image_path).exists():
            img_path = Path(image_path)
            logger.info(f"Đang đính kèm ảnh thiết kế vào Cascade: {img_path.name}...")
            if copy_image_to_clipboard(img_path):
                time.sleep(0.3)
                self._send_hotkey("ctrl+v")
                logger.info("Chờ 2.0s để Cascade tải lên và hiển thị ảnh đính kèm...")
                time.sleep(2.0)
            else:
                logger.warning(f"Không thể sao chép ảnh {img_path} vào clipboard.")

        # 4. Nạp prompt văn bản UTF-8 vào clipboard và dán (Ctrl+V) để bảo toàn dấu tiếng Việt & xuống dòng
        logger.info(f"Đang dán prompt văn bản ({len(prompt_text)} ký tự) vào Cascade...")
        if copy_text_to_clipboard(prompt_text):
            time.sleep(0.25)
            self._send_hotkey("ctrl+v")
            time.sleep(1.2)
        else:
            # Dự phòng gửi từng ký tự Unicode qua WM_CHAR (thay newline bằng Shift+Enter / space)
            logger.warning("Không thể copy clipboard, chuyển sang nhập ký tự qua WM_CHAR...")
            for ch in prompt_text:
                if ch == "\n":
                    win32gui.PostMessage(target_hwnd, win32con.WM_CHAR, ord(" "), 0)
                else:
                    win32gui.PostMessage(target_hwnd, win32con.WM_CHAR, ord(ch), 0)
                time.sleep(0.004)
            time.sleep(1.0)

        # 5. Chụp ảnh minh chứng trước khi gửi
        before_file = log_dir / "windsurf_before_send.png"
        self.capture_window_screenshot(before_file)
        logger.info(f"Đã chụp ảnh trước khi gửi lưu tại: {before_file}")

        # 6. Gửi lệnh tới Cascade (Enter + xác minh trực quan + bấm nút Send mũi tên lên nếu cần)
        logger.info("Đang gửi lệnh (Submit / Enter) cho Windsurf Cascade...")
        hwnd_rect = win32gui.GetWindowRect(hwnd)
        win_w = max(hwnd_rect[2] - hwnd_rect[0], 1)
        win_h = max(hwnd_rect[3] - hwnd_rect[1], 1)

        self._send_hotkey("enter")
        time.sleep(0.8)

        # Kiểm tra xem prompt đã thực sự được gửi đi chưa (chỉ so sánh vùng text/thumbnail, tránh nhiễu hover nút Send)
        def _is_still_unsubmitted() -> bool:
            chk_path: Optional[Path] = None
            try:
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
                    chk_path = Path(tf.name)
                self.capture_window_screenshot(chk_path)
                with Image.open(before_file) as im_b, Image.open(chk_path) as im_c:
                    b_rgb = im_b.convert("RGB")
                    c_rgb = im_c.convert("RGB")
                    iw, ih = b_rgb.size
                    box = (int(iw * 0.815), int(ih * 0.68), int(iw * 0.945), int(ih * 0.845))
                    diff = ImageChops.difference(b_rgb.crop(box), c_rgb.crop(box))
                    stat = ImageStat.Stat(diff)
                    rms = sum(stat.rms) / max(len(stat.rms), 1)
                    logger.debug(f"Submit check RMS diff vs before_send = {rms:.3f}")
                    return rms < 6.0
            except Exception:
                return False
            finally:
                if chk_path is not None:
                    chk_path.unlink(missing_ok=True)

        if _is_still_unsubmitted():
            logger.info("Phím Enter chưa kích hoạt gửi, tiến hành click nút Send (↑) trong Cascade...")
            clicked_uia = False
            try:
                send_btns = self._find_uia_elements(
                    control_types=("Button",),
                    name_keywords=("send", "submit"),
                    max_nodes=500,
                )
                for btn in send_btns:
                    try:
                        brect = btn.rectangle()
                        if brect.left >= hwnd_rect[0] + int(win_w * 0.50) and btn.is_enabled():
                            name = (btn.element_info.name or "").strip().lower()
                            if name in ("send", "send message", "submit"):
                                btn.click_input()
                                clicked_uia = True
                                logger.debug(f"Đã bấm nút gửi qua UIA: '{name}'.")
                                break
                    except Exception:
                        continue
            except Exception:
                pass

            if not clicked_uia:
                self._click_client_coord(int(win_w * 0.9685), int(win_h * 0.869))
                time.sleep(0.5)
                if _is_still_unsubmitted():
                    self._click_client_coord(int(win_w * 0.9630), int(win_h * 0.914))
                    time.sleep(1.0)

            # Nếu đang gửi kèm ảnh mà model mặc định (vd: SWE-2 Flash) không hỗ trợ vision -> tự chuyển sang model hỗ trợ ảnh (SWE-1.6)
            if _is_still_unsubmitted() and image_path is not None:
                logger.info(
                    "Model hiện tại không gửi được prompt kèm ảnh; đang chuyển sang model hỗ trợ Vision trong Windsurf..."
                )
                self._click_client_coord(int(win_w * 0.910), int(win_h * 0.869))
                time.sleep(0.8)
                self._click_client_coord(int(win_w * 0.850), int(win_h * 0.556))
                time.sleep(0.5)
                self._send_hotkey("escape")
                time.sleep(0.3)
                self._click_client_coord(int(win_w * 0.9685), int(win_h * 0.869))
                time.sleep(1.0)

            # Fallback cuối: Ctrl+Enter
            if _is_still_unsubmitted():
                self._click_client_coord(int(win_w * 0.89), int(win_h * 0.78))
                time.sleep(0.2)
                self._send_hotkey("ctrl+enter")
                time.sleep(0.5)
                self._click_client_coord(int(win_w * 0.9685), int(win_h * 0.869))
                time.sleep(0.5)

        # 7. Chờ 3.0s để Cascade bắt đầu suy luận/sinh code và chụp ảnh sau khi gửi
        logger.info("Chờ 3.0s để Windsurf Cascade bắt đầu xử lý/sinh code...")
        time.sleep(3.0)

        after_file = log_dir / "windsurf_prompt_submitted.png"
        self.capture_window_screenshot(after_file)
        logger.info(f"Đã chụp ảnh sau khi gửi lệnh lưu tại: {after_file}")

        self._start_confirmation_watcher()
        logger.success("Đã hoàn tất submit prompt cho Windsurf Cascade!")
        return True

    def _start_confirmation_watcher(self) -> None:
        """Khởi chạy luồng nền tự động bấm Reject nếu Cascade dừng chờ duyệt lệnh terminal (Allow / Reject)."""
        self._stop_confirmation_watcher()
        self._watcher_stop_event.clear()

        def _loop():
            com_initialized = False
            try:
                import comtypes
                comtypes.CoInitialize()
                com_initialized = True
            except Exception:
                pass
            try:
                ensure_interactive_desktop()
                while not self._watcher_stop_event.wait(4.0):
                    if self.window is None:
                        break
                    try:
                        self._handle_pending_confirmation_if_any()
                    except Exception as ex:
                        logger.debug(f"Windsurf confirmation watcher error: {ex}")
            finally:
                if com_initialized:
                    try:
                        import comtypes
                        comtypes.CoUninitialize()
                    except Exception:
                        pass

        self._watcher_thread = threading.Thread(target=_loop, daemon=True, name="windsurf-confirm-watcher")
        self._watcher_thread.start()

    def _stop_confirmation_watcher(self) -> None:
        """Dừng luồng nền theo dõi hộp thoại xác nhận Cascade."""
        self._watcher_stop_event.set()
        if self._watcher_thread is not None and self._watcher_thread.is_alive():
            self._watcher_thread.join(timeout=2.0)
        self._watcher_thread = None

    def _handle_pending_confirmation_if_any(self) -> bool:
        """Nếu Cascade dừng chờ xác nhận 'Run a command?' (Allow / Reject), bấm Reject để viết file trực tiếp."""
        try:
            if self.window is None:
                return False
            hwnd = self.window.handle
            rect = win32gui.GetWindowRect(hwnd)
            w = max(rect[2] - rect[0], 1)
            h = max(rect[3] - rect[1], 1)
            root_win = self.window
            if threading.current_thread() is not threading.main_thread():
                root_win = pywinauto.Desktop(backend="uia").window(handle=hwnd).wrapper_object()

            has_allow = False
            reject_btn = None
            for ct in ("Button", "SplitButton", "MenuItem"):
                try:
                    nodes = root_win.descendants(control_type=ct)
                except Exception:
                    continue
                for btn in nodes:
                    try:
                        brect = btn.rectangle()
                        if (
                            brect.left < rect[0] + int(w * 0.72)
                            or brect.top < rect[1] + int(h * 0.25)
                            or brect.bottom > rect[1] + int(h * 0.85)
                            or not btn.is_visible()
                            or not btn.is_enabled()
                        ):
                            continue
                        name = (btn.element_info.name or "").strip().lower()
                        if name == "allow" or name.startswith("allow ") or name.startswith("allow("):
                            has_allow = True
                        elif name == "reject" or name.startswith("reject ") or name.startswith("reject("):
                            reject_btn = btn
                    except Exception:
                        continue

            if reject_btn is not None and has_allow:
                logger.info(
                    f"Phát hiện Windsurf Cascade chờ duyệt lệnh terminal ('{reject_btn.element_info.name}') "
                    "-> tự động bấm Reject để AI tạo file trực tiếp."
                )
                try:
                    reject_btn.click_input()
                except Exception:
                    br = reject_btn.rectangle()
                    cx = (br.left + br.right) // 2 - rect[0]
                    cy = (br.top + br.bottom) // 2 - rect[1]
                    self._click_client_coord(cx, cy)
                time.sleep(1.5)
                return True
        except Exception as e:
            logger.debug(f"Lỗi kiểm tra xác nhận Cascade: {e}")
        return False

    # ------------------------------------------------------------------
    # 7. Phát hiện trạng thái bận của Cascade
    # ------------------------------------------------------------------
    def _has_stop_or_busy_ui_indicator(self) -> bool:
        """Kiểm tra UIA xem Cascade có đang hiển thị nút Stop/Cancel hay trạng thái Generating không."""
        try:
            rect = win32gui.GetWindowRect(self.window.handle)
            w = max(rect[2] - rect[0], 1)
            btns = self._find_uia_elements(
                control_types=("Button",),
                name_keywords=("stop", "cancel generation", "abort"),
                max_nodes=500,
            )
            for btn in btns:
                try:
                    brect = btn.rectangle()
                    if brect.left >= rect[0] + int(w * 0.45) and btn.is_visible() and btn.is_enabled():
                        name = (btn.element_info.name or "").strip().lower()
                        if name in ("stop", "stop generating", "stop cascade", "cancel", "cancel generation"):
                            logger.debug(f"Windsurf UIA phát hiện nút dừng đang hoạt động: '{name}'")
                            return True
                except Exception:
                    continue
        except Exception:
            pass
        return False

    def is_agent_busy(self) -> bool:
        """Phát hiện Cascade còn đang suy luận/sinh code bằng kết hợp UIA và Visual RMS Diff."""
        ensure_interactive_desktop()
        if self.window is None:
            return False

        # 1. Kiểm tra dấu hiệu nút Stop trên giao diện Cascade
        if self._has_stop_or_busy_ui_indicator():
            return True

        # 2. Đo biến thiên hình ảnh (Visual RMS Diff) trên khung Cascade bên phải
        p1: Optional[Path] = None
        p2: Optional[Path] = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f1, \
                 tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f2:
                p1, p2 = Path(f1.name), Path(f2.name)

            self.capture_window_screenshot(p1)
            time.sleep(1.2)
            self.capture_window_screenshot(p2)

            with Image.open(p1) as img1, Image.open(p2) as img2:
                im1 = img1.convert("RGB")
                im2 = img2.convert("RGB")

            w, h = im1.size
            crop_box = (int(w * 0.65), 0, w, h)
            panel1 = im1.crop(crop_box)
            panel2 = im2.crop(crop_box)

            diff = ImageChops.difference(panel1, panel2)
            stat = ImageStat.Stat(diff)
            rms = sum(stat.rms) / max(len(stat.rms), 1)

            is_busy = rms > 0.8
            logger.debug(
                f"Windsurf is_agent_busy: visual RMS diff = {rms:.3f} -> busy = {is_busy}"
            )
            return is_busy
        except Exception as e:
            logger.warning(f"Lỗi khi kiểm tra Windsurf is_agent_busy: {e}")
            return False
        finally:
            if p1 is not None:
                p1.unlink(missing_ok=True)
            if p2 is not None:
                p2.unlink(missing_ok=True)

    # ------------------------------------------------------------------
    # 8. Chấp nhận thay đổi (Accept All) và lưu toàn bộ file xuống đĩa
    # ------------------------------------------------------------------
    def accept_changes_if_any(self) -> bool:
        """Nhấn Accept All (nếu có) trong Cascade và gửi Ctrl+S / Save All để ghi đủ file xuống đĩa."""
        ensure_interactive_desktop()
        if self.window is None:
            return False

        logger.info("Đang kiểm tra và chấp nhận (Accept All / Save All) các thay đổi trong Windsurf...")
        self._stop_confirmation_watcher()
        try:
            try:
                self.window.set_focus()
            except Exception:
                pass
            time.sleep(0.3)

            # 1. Tìm và bấm nút Accept All / Keep All qua UIA nếu đang hiển thị
            accepted_via_ui = False
            try:
                accept_btns = self._find_uia_elements(
                    control_types=("Button",),
                    name_keywords=("accept all", "keep all", "accept"),
                    max_nodes=600,
                )
                for btn in accept_btns:
                    try:
                        name = (btn.element_info.name or "").strip().lower()
                        if name in ("accept all", "keep all", "accept all changes", "accept"):
                            if btn.is_visible() and btn.is_enabled():
                                btn.click_input()
                                accepted_via_ui = True
                                logger.info(f"Đã bấm nút chấp nhận thay đổi trên giao diện: '{name}'.")
                                time.sleep(0.4)
                    except Exception:
                        continue
            except Exception as e:
                logger.debug(f"Không tìm thấy nút Accept All qua UIA: {e}")

            # 2. Gửi phím tắt Accept All trong file của Cascade (Ctrl+Enter) và Accept Step (Alt+Enter)
            if not accepted_via_ui:
                self._send_hotkey("alt+enter")
                time.sleep(0.25)
                self._send_hotkey("ctrl+enter")
                time.sleep(0.3)

            # 3. Lưu file hiện tại (Ctrl+S) và Lưu tất cả file (Ctrl+K, S)
            self._send_hotkey("ctrl+s")
            time.sleep(0.25)
            self._send_hotkey("ctrl+k")
            time.sleep(0.15)
            self._send_hotkey("s")
            time.sleep(0.5)

            logger.info("Đã hoàn tất tín hiệu Accept All / Save All trong Windsurf.")
            return True
        except Exception as e:
            logger.warning(f"Lỗi khi accept_changes_if_any trong Windsurf: {e}")
            return False

    # ------------------------------------------------------------------
    # 9. Xuất cây UI Automation
    # ------------------------------------------------------------------
    def dump_ui_tree(self, output_file: Path, max_depth: int = 4, max_elements: int = 250) -> bool:
        """Xuất cấu trúc cây UI Automation của Windsurf ra file text UTF-8."""
        ensure_interactive_desktop()
        if self.window is None:
            logger.error("Chưa kết nối tới cửa sổ Windsurf để dump cây UI!")
            return False

        output_file.parent.mkdir(parents=True, exist_ok=True)
        logger.info(f"Bắt đầu dò cây giao diện UI của Windsurf (max_depth={max_depth})...")

        lines: List[str] = ["UI AUTOMATION TREE DUMP - WINDSURF"]
        try:
            lines.append(f"Window Title: {self.window.window_text()}")
            lines.append(f"Handle: {self.window.handle}")
        except Exception:
            pass
        lines.append("=" * 80)
        lines.append(f"{'Depth':<6} | {'ControlType':<20} | {'AutomationId':<25} | {'Name'}")
        lines.append("-" * 80)

        count = [0]

        def _traverse(element: Any, depth: int) -> None:
            if depth > max_depth or count[0] >= max_elements:
                return
            try:
                c_type = element.element_info.control_type or "Unknown"
                name = (element.element_info.name or "").strip().replace("\n", " ")
                auto_id = element.element_info.automation_id or ""
                indent = "  " * depth
                lines.append(
                    f"{depth:<6} | {indent + c_type:<20} | {auto_id[:24]:<25} | {name[:40]}"
                )
                count[0] += 1
                for child in element.children():
                    _traverse(child, depth + 1)
            except Exception:
                pass

        try:
            _traverse(self.window, 0)
            lines.append("=" * 80)
            lines.append(f"Tổng số phần tử đã dò: {count[0]}")

            with open(output_file, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))

            logger.info(f"Đã xuất cây UI Windsurf ({count[0]} phần tử) vào: {output_file}")
            return True
        except Exception as e:
            logger.error(f"Lỗi khi dump cây UI Windsurf: {e}")
            return False

    # ------------------------------------------------------------------
    # 10. Đóng IDE an toàn
    # ------------------------------------------------------------------
    def close_ide(self, timeout: float = 5.0) -> bool:
        """Đóng cửa sổ và tiến trình Windsurf an toàn, sạch sẽ."""
        ensure_interactive_desktop()
        self._stop_confirmation_watcher()
        logger.info("Đang đóng cửa sổ Windsurf an toàn...")
        closed = False

        if self.window is not None:
            try:
                hwnd = self.window.handle
                self.window.close()
                closed = True
                time.sleep(1.0)
                if win32gui.IsWindow(hwnd):
                    win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
                    time.sleep(0.8)
            except Exception as e:
                logger.warning(
                    f"Không thể close() qua window handle ({e}), thử đóng qua process..."
                )

        if self.process is not None:
            try:
                if self.process.poll() is None:
                    self.process.terminate()
                    self.process.wait(timeout=timeout)
                closed = True
                logger.info("Tiến trình Windsurf đã kết thúc.")
            except Exception:
                try:
                    self.process.kill()
                    closed = True
                except Exception:
                    pass

        self.window = None
        self.process = None
        return closed
