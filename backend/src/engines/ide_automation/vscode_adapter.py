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


class VSCodeAdapter(BaseIDEAdapter):
    """IDE Adapter chuyên trách điều khiển Visual Studio Code + GitHub Copilot Agent qua GUI Automation."""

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
        super().__init__(ide_name="vscode", settings=settings)
        self.tools_config = tools_config or load_tools()
        self.tool_meta = self.tools_config.tools.get("vscode")
        self._copilot_shortcut = (
            self.tool_meta.shortcut if self.tool_meta and self.tool_meta.shortcut else "ctrl+shift+i"
        )
        self._fixed_model = (
            self.tool_meta.fixed_model if self.tool_meta and self.tool_meta.fixed_model else "gpt-4o"
        )
        self._watcher_stop_event = threading.Event()
        self._watcher_thread: Optional[threading.Thread] = None
        self._static_complete_streak: int = 0

    # ------------------------------------------------------------------
    # 1. Dò tìm đường dẫn thực thi Code.exe
    # ------------------------------------------------------------------
    def resolve_executable_path(self) -> Path:
        r"""Dò tìm đường dẫn file thực thi Visual Studio Code (Code.exe) trên Windows.

        Thứ tự ưu tiên:
        1. config/settings.yaml (executables.vscode)
        2. Lệnh trong PATH (shutil.which('code')) -> ánh xạ bin/code.cmd sang Code.exe
        3. %LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe
        4. %ProgramFiles% / %ProgramFiles(x86)% và các ổ đĩa cài đặt phổ biến (D:, E:)
        5. Shortcut (.lnk) trong Desktop và Start Menu
        """
        candidate_paths: List[Path] = []

        # 1. Từ file cấu hình settings.yaml
        if self.settings and self.settings.executables.vscode:
            raw_path = self.settings.executables.vscode
            expanded = os.path.expandvars(raw_path)
            candidate_paths.append(Path(expanded))

        # 2. Từ PATH (shutil.which('code'))
        which_code = shutil.which("code")
        if which_code:
            p = Path(which_code)
            if p.suffix.lower() in (".cmd", ".bat") and p.parent.name.lower() == "bin":
                parent_exe = p.parent.parent / "Code.exe"
                if parent_exe.is_file():
                    candidate_paths.append(parent_exe)
            candidate_paths.append(p)

        # 3. Local AppData mặc định của VS Code User Installer
        local_app_data = os.environ.get("LOCALAPPDATA", "")
        if local_app_data:
            candidate_paths.append(
                Path(local_app_data) / "Programs" / "Microsoft VS Code" / "Code.exe"
            )

        # 4. Program Files & các ổ đĩa phổ biến
        for env_var in ("ProgramFiles", "ProgramFiles(x86)"):
            base = os.environ.get(env_var, "")
            if base:
                candidate_paths.append(Path(base) / "Microsoft VS Code" / "Code.exe")

        for drive_path in (
            Path(r"D:\VScode\Microsoft VS Code\Code.exe"),
            Path(r"D:\Microsoft VS Code\Code.exe"),
            Path(r"E:\Microsoft VS Code\Code.exe"),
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
                for lnk in s_dir.rglob("*code*.lnk"):
                    try:
                        import win32com.client
                        shell = win32com.client.Dispatch("WScript.Shell")
                        shortcut = shell.CreateShortcut(str(lnk))
                        target = shortcut.TargetPath or ""
                        if target.lower().endswith("code.exe"):
                            candidate_paths.append(Path(target))
                    except Exception:
                        pass

        # Loại trùng lặp và kiểm tra tệp thực tế tồn tại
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
                    logger.info(f"Đã tìm thấy Visual Studio Code tại: {self.executable_path}")
                    return self.executable_path
            except Exception:
                continue

        searched = "\n - " + "\n - ".join(str(p) for p in unique_candidates)
        raise FileNotFoundError(
            f"Không tìm thấy file thực thi 'Code.exe' (Visual Studio Code) trên Windows. "
            f"Đã tìm tại:{searched}"
        )

    # ------------------------------------------------------------------
    # 2. Khởi chạy Visual Studio Code
    # ------------------------------------------------------------------
    def launch_ide(self, workspace_dir: Path) -> bool:
        """Khởi chạy Code.exe mở trực tiếp thư mục workspace_dir với các cờ Electron chuẩn."""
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

        clean_env = os.environ.copy()
        clean_env.pop("ELECTRON_RUN_AS_NODE", None)
        clean_env.pop("VSCODE_DEV", None)

        startupinfo = subprocess.STARTUPINFO()
        startupinfo.lpDesktop = r"WinSta0\Default"

        cwd = str(exe.parent)
        logger.info(f"Đang khởi chạy Visual Studio Code: {' '.join(cmd)}")
        try:
            self.process = subprocess.Popen(
                cmd,
                cwd=cwd,
                env=clean_env,
                startupinfo=startupinfo,
            )
            self.workspace_dir = resolved_workspace
            logger.info(f"Đã kích hoạt tiến trình VS Code (PID: {self.process.pid})")
            return True
        except Exception as e:
            logger.error(f"Khởi chạy VS Code thất bại: {e}")
            return False

    # ------------------------------------------------------------------
    # 3. Kết nối cửa sổ & Focus / Maximize
    # ------------------------------------------------------------------
    @staticmethod
    def _is_vscode_title(title: str) -> bool:
        low = title.lower()
        return "visual studio code" in low

    def connect_window(self, timeout: int = 25) -> bool:
        """Tìm và kết nối tới cửa sổ chính của Visual Studio Code chứa workspace_dir."""
        ensure_interactive_desktop()
        logger.info(f"Đang dò tìm cửa sổ Visual Studio Code (timeout={timeout}s)...")
        start_time = time.time()
        folder_name = self.workspace_dir.name if self.workspace_dir else "current_run"
        best_window = None

        while time.time() - start_time < timeout:
            ensure_interactive_desktop()

            # 1. Quét qua win32gui EnumWindows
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
                        if folder_name.lower() in low_title and self._is_vscode_title(title):
                            app = pywinauto.Application(backend="uia").connect(handle=h)
                            self.window = app.window(handle=h)
                            logger.info(
                                f"Đã kết nối thành công tới cửa sổ VS Code: '{title}' (HWND: {h})"
                            )
                            return True

                        if (
                            folder_name.lower() in low_title
                            and "cursor" not in low_title
                            and "devin" not in low_title
                            and "windsurf" not in low_title
                            and "antigravity" not in low_title
                        ):
                            app = pywinauto.Application(backend="uia").connect(handle=h)
                            self.window = app.window(handle=h)
                            logger.info(
                                f"Đã kết nối tới cửa sổ workspace VS Code: '{title}' (HWND: {h})"
                            )
                            return True

                        if self._is_vscode_title(title) and best_window is None:
                            app = pywinauto.Application(backend="uia").connect(handle=h)
                            best_window = app.window(handle=h)
                    except Exception:
                        continue
            except Exception as e:
                logger.debug(f"Đang quét cửa sổ VS Code qua win32gui... ({e})")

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
                        if folder_name.lower() in low_title and self._is_vscode_title(title):
                            self.window = win
                            logger.info(
                                f"Đã kết nối tới cửa sổ VS Code qua UIA: '{title}' (Handle: {win.handle})"
                            )
                            return True
                        elif self._is_vscode_title(title) and best_window is None:
                            best_window = win
                    except Exception:
                        continue
            except Exception as e:
                logger.debug(f"Đang quét cửa sổ VS Code qua Desktop UIA... ({e})")

            time.sleep(1.0)

        if best_window is not None:
            self.window = best_window
            logger.info(
                f"Đã kết nối tới cửa sổ VS Code (dự phòng): '{best_window.window_text()}' "
                f"(Handle: {best_window.handle})"
            )
            return True

        logger.error(f"Hết thời gian {timeout}s: Không tìm thấy cửa sổ Visual Studio Code.")
        return False

    def focus_and_maximize(self) -> bool:
        """Khôi phục, phóng to toàn màn hình, đưa VS Code lên tiền cảnh, chụp ảnh và xuất cây UI."""
        ensure_interactive_desktop()
        if self.window is None:
            logger.error("Chưa kết nối tới cửa sổ VS Code nào để focus!")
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

            # Chờ Electron và Copilot Chat extension khởi động xong
            time.sleep(5.0)

            log_dir = LOGS_DIR
            screenshot_path = log_dir / "vscode_launched.png"
            self.capture_window_screenshot(screenshot_path)

            tree_path = log_dir / "vscode_ui_tree.txt"
            self.dump_ui_tree(tree_path, max_depth=4)

            logger.info("Đã focus, phóng to cửa sổ VS Code, chụp ảnh xác nhận và xuất cây UI.")
            return True
        except Exception as e:
            logger.error(f"Lỗi khi focus/maximize cửa sổ VS Code: {e}")
            return False

    # ------------------------------------------------------------------
    # 4. Tiện ích nhập phím / chuột & dò UIA bên trong Electron
    # ------------------------------------------------------------------
    def _get_target_render_hwnd(self) -> int:
        """Tìm child window Chrome_RenderWidgetHostHWND nhận input của VS Code."""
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
        """Gửi tổ hợp phím đọc từ cấu hình (ví dụ: 'ctrl+shift+i', 'ctrl+l', 'ctrl+v')."""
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
            "up": win32con.VK_UP,
            "down": win32con.VK_DOWN,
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
        """Click chuột trái thật tại tọa độ tương đối trong cửa sổ VS Code."""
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
        max_nodes: int = 900,
        root_win: Any = None,
    ) -> List[Any]:
        """Tìm phần tử UIA trong cửa sổ VS Code bằng truy vấn UIA descendants (nhanh, không bỏ sót panel phải)."""
        results: List[Any] = []
        target_win = root_win if root_win is not None else self.window
        if target_win is None:
            return results

        types_to_query = control_types or ("Button", "Edit", "Document")
        for ct in types_to_query:
            try:
                nodes = target_win.descendants(control_type=ct)
                for node in nodes:
                    try:
                        name = (node.element_info.name or "").strip()
                        low_name = name.lower()
                        if name_keywords is None or any(kw in low_name for kw in name_keywords):
                            results.append(node)
                    except Exception:
                        continue
            except Exception:
                continue
        return results

    def _dismiss_notifications_if_any(self) -> None:
        """Đóng thông báo nổi (ví dụ: Git parent repo toast) ở góc dưới phải để không che khung Copilot."""
        try:
            hwnd = self.window.handle
            rect = win32gui.GetWindowRect(hwnd)
            w = max(rect[2] - rect[0], 1)
            h = max(rect[3] - rect[1], 1)
            self._click_client_coord(int(w * 0.45), int(h * 0.25))
            time.sleep(0.15)
            self._send_hotkey("escape")
            time.sleep(0.2)
        except Exception:
            pass

    def _ensure_agent_mode(self) -> None:
        """Kiểm tra và đảm bảo Copilot Chat đang ở chế độ Agent (tự động tạo/sửa file trong workspace)."""
        try:
            hwnd = self.window.handle
            win_rect = win32gui.GetWindowRect(hwnd)
            win_w = max(win_rect[2] - win_rect[0], 1)

            # Tìm nút bộ chọn chế độ (Set Mode / Ask / Edit / Agent) qua UIA
            mode_btns = self._find_uia_elements(
                control_types=("Button", "MenuItem", "ComboBox"),
                name_keywords=("set mode", "chat mode", "ask", "edit", "agent"),
                max_nodes=800,
            )
            for btn in mode_btns:
                try:
                    name = (btn.element_info.name or "").strip().lower()
                    brect = btn.rectangle()
                    if brect.left < win_rect[0] + int(win_w * 0.50):
                        continue
                    # Nếu nút hiện tại đã là 'Agent' -> đạt yêu cầu
                    if "agent" in name and ("set mode" in name or name == "agent"):
                        logger.info(f"Xác nhận Copilot đã ở chế độ Agent ('{btn.element_info.name}').")
                        return
                    # Nếu đang ở chế độ Ask hoặc Edit -> mở dropdown để chọn Agent
                    if any(k in name for k in ("set mode", "ask", "edit")) and "edit" not in ("editor",):
                        if name in ("ask", "edit") or "set mode" in name or "chat mode" in name:
                            btn.click_input()
                            time.sleep(0.5)
                            agent_items = self._find_uia_elements(
                                control_types=("MenuItem", "ListItem", "Button"),
                                name_keywords=("agent",),
                                max_nodes=400,
                            )
                            for item in agent_items:
                                iname = (item.element_info.name or "").strip().lower()
                                if iname.startswith("agent"):
                                    item.click_input()
                                    logger.info("Đã chuyển Copilot Chat sang chế độ Agent qua UIA.")
                                    time.sleep(0.4)
                                    return
                            self._send_hotkey("escape")
                            return
                except Exception:
                    continue
        except Exception as e:
            logger.debug(f"Không kiểm tra được chế độ Agent của Copilot qua UIA: {e}")

    # ------------------------------------------------------------------
    # 5. Mở khung GitHub Copilot Chat (Agent) & Focus ô nhập liệu
    # ------------------------------------------------------------------
    def open_agent_panel(self) -> bool:
        """Mở khung GitHub Copilot Chat (theo phím tắt trong config/tools.yaml), tạo phiên mới và focus ô nhập."""
        ensure_interactive_desktop()
        if self.window is None:
            logger.error("Chưa kết nối tới cửa sổ VS Code để mở Copilot Chat!")
            return False

        logger.info(
            f"Đang mở và kích hoạt GitHub Copilot Agent (shortcut='{self._copilot_shortcut}')..."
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

            # 1. Đóng thông báo nổi nếu có
            self._dismiss_notifications_if_any()

            # 2. Kiểm tra xem khung Copilot Chat đã mở chưa; nếu chưa thì mở bằng phím tắt trong config/tools.yaml
            existing_inputs = self._find_uia_elements(
                control_types=("Edit",),
                name_keywords=("chat input",),
            )
            if not existing_inputs:
                self._send_hotkey(self._copilot_shortcut)
                time.sleep(2.0)

            # 3. Tạo phiên chat mới sạch sẽ bằng nút 'New Chat' qua UIA (hoặc Ctrl+N)
            new_chat_clicked = False
            try:
                nc_btns = self._find_uia_elements(
                    control_types=("Button",),
                    name_keywords=("new chat",),
                )
                for btn in nc_btns:
                    try:
                        brect = btn.rectangle()
                        if brect.left >= rect[0] + int(w * 0.65) and btn.is_visible() and btn.is_enabled():
                            btn.click_input()
                            new_chat_clicked = True
                            logger.info(f"Đã mở phiên Copilot Chat mới qua UIA ('{btn.element_info.name}').")
                            time.sleep(0.8)
                            break
                    except Exception:
                        continue
            except Exception:
                pass
            if not new_chat_clicked:
                self._send_hotkey("ctrl+l")
                time.sleep(0.8)

            # 4. Đảm bảo đang ở chế độ Agent
            self._ensure_agent_mode()

            # 5. Tìm trực tiếp ô nhập liệu của Copilot Chat qua UIA
            chat_input = None
            edits = self._find_uia_elements(
                control_types=("Edit", "Document"),
                max_nodes=900,
            )
            best_score = -1
            for el in edits:
                try:
                    erect = el.rectangle()
                    ew = erect.width()
                    eh = erect.height()
                    if ew < 120 or eh < 18:
                        continue
                    if eh > int(h_len * 0.50):
                        continue
                    name = (el.element_info.name or "").strip().lower()
                    if any(skip in name for skip in ("search", "find", "command palette", "filter", "quick open")):
                        continue

                    score = 0
                    if erect.left >= rect[0] + int(w * 0.45):
                        score += 3
                    if any(kw in name for kw in ("chat", "copilot", "ask", "edit", "agent", "message", "prompt")):
                        score += 5
                    if erect.top >= rect[1] + int(h_len * 0.45):
                        score += 2

                    if score > best_score:
                        best_score = score
                        chat_input = el
                except Exception:
                    continue

            if chat_input is not None and best_score >= 3:
                try:
                    erect = chat_input.rectangle()
                    cx = (erect.left + erect.right) // 2 - rect[0]
                    cy = (erect.top + erect.bottom) // 2 - rect[1]
                    self._click_client_coord(cx, cy)
                    try:
                        chat_input.set_focus()
                    except Exception:
                        pass
                    logger.info(
                        f"Đã định vị và focus ô nhập Copilot Chat qua UIA "
                        f"(name='{chat_input.element_info.name}', pos=({cx},{cy}))."
                    )
                    time.sleep(0.3)
                    return True
                except Exception as e:
                    logger.debug(f"Focus ô nhập Copilot qua UIA thất bại ({e}), dùng fallback tọa độ.")

            # 6. Fallback: Click vào ô nhập mặc định của Secondary Side Bar bên phải (x≈87%, y≈86%)
            rel_x = int(w * 0.87)
            rel_y = int(h_len * 0.86)
            self._click_client_coord(rel_x, rel_y)
            time.sleep(0.4)
            logger.info(f"Đã kích hoạt ô nhập Copilot tại tọa độ dự phòng ({rel_x}, {rel_y}).")
            return True
        except Exception as e:
            logger.error(f"Lỗi khi mở Copilot Agent panel: {e}")
            return False

    # ------------------------------------------------------------------
    # 6. Nạp Prompt (text_only / text_image) và nhấn gửi
    # ------------------------------------------------------------------
    def submit_prompt(self, prompt_text: str, image_path: Optional[Path] = None) -> bool:
        """Dọn sạch ô nhập Copilot Agent, đính kèm ảnh (nếu có), dán prompt UTF-8 và gửi lệnh."""
        ensure_interactive_desktop()
        if self.window is None:
            logger.error("Chưa kết nối tới cửa sổ VS Code để submit prompt!")
            return False

        log_dir = LOGS_DIR
        hwnd = self.window.handle
        target_hwnd = self._get_target_render_hwnd()

        # 1. Focus vào ô nhập Copilot Agent
        if not self.open_agent_panel():
            logger.error("Không thể focus vào ô nhập Copilot Agent.")
            return False

        time.sleep(0.4)

        # 2. Dọn sạch nội dung cũ trong ô nhập
        self._send_hotkey("ctrl+a")
        time.sleep(0.1)
        self._send_hotkey("backspace")
        time.sleep(0.1)
        self._send_hotkey("backspace")
        time.sleep(0.2)

        # 3. Điều kiện text_image: Nạp ảnh tham chiếu (CF_DIB) và dán vào ô chat Copilot
        if image_path is not None and Path(image_path).exists():
            img_path = Path(image_path)
            logger.info(f"Đang đính kèm ảnh thiết kế vào Copilot Agent: {img_path.name}...")
            if copy_image_to_clipboard(img_path):
                time.sleep(0.3)
                self._send_hotkey("ctrl+v")
                logger.info("Chờ 2.0s để GitHub Copilot nạp ảnh đính kèm...")
                time.sleep(2.0)
            else:
                logger.warning(f"Không thể sao chép ảnh {img_path} vào clipboard.")

        # 4. Nạp prompt văn bản UTF-8 vào clipboard và dán (Ctrl+V)
        logger.info(f"Đang dán prompt văn bản ({len(prompt_text)} ký tự) vào Copilot Agent...")
        if copy_text_to_clipboard(prompt_text):
            time.sleep(0.25)
            self._send_hotkey("ctrl+v")
            time.sleep(1.2)
        else:
            logger.warning("Không thể copy clipboard, chuyển sang nhập ký tự qua WM_CHAR...")
            for ch in prompt_text:
                if ch == "\n":
                    win32gui.PostMessage(target_hwnd, win32con.WM_CHAR, ord(" "), 0)
                else:
                    win32gui.PostMessage(target_hwnd, win32con.WM_CHAR, ord(ch), 0)
                time.sleep(0.004)
            time.sleep(1.0)

        # 5. Chụp ảnh minh chứng trước khi gửi
        before_file = log_dir / "vscode_before_send.png"
        self.capture_window_screenshot(before_file)
        logger.info(f"Đã chụp ảnh trước khi gửi lưu tại: {before_file}")

        # 6. Gửi lệnh (Enter + xác minh trực quan + fallback nút Send / Ctrl+Enter)
        logger.info("Đang gửi lệnh (Submit / Enter) cho GitHub Copilot Agent...")
        hwnd_rect = win32gui.GetWindowRect(hwnd)
        win_w = max(hwnd_rect[2] - hwnd_rect[0], 1)
        win_h = max(hwnd_rect[3] - hwnd_rect[1], 1)

        self._send_hotkey("enter")
        time.sleep(0.9)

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
                    box = (int(iw * 0.72), int(ih * 0.70), int(iw * 0.96), int(ih * 0.92))
                    diff = ImageChops.difference(b_rgb.crop(box), c_rgb.crop(box))
                    stat = ImageStat.Stat(diff)
                    rms = sum(stat.rms) / max(len(stat.rms), 1)
                    logger.debug(f"VS Code submit check RMS diff vs before_send = {rms:.3f}")
                    return rms < 3.0
            except Exception:
                return False
            finally:
                if chk_path is not None:
                    chk_path.unlink(missing_ok=True)

        if _is_still_unsubmitted():
            logger.info("Phím Enter chưa kích hoạt gửi, tìm nút Send của Copilot Chat...")
            clicked_uia = False
            try:
                send_btns = self._find_uia_elements(
                    control_types=("Button",),
                    name_keywords=("send", "submit"),
                    max_nodes=600,
                )
                for btn in send_btns:
                    try:
                        brect = btn.rectangle()
                        if brect.left >= hwnd_rect[0] + int(win_w * 0.50) and btn.is_enabled():
                            name = (btn.element_info.name or "").strip().lower()
                            if "send" in name or "submit" in name:
                                btn.click_input()
                                clicked_uia = True
                                logger.info(f"Đã bấm nút gửi Copilot qua UIA: '{btn.element_info.name}'.")
                                time.sleep(0.8)
                                break
                    except Exception:
                        continue
            except Exception:
                pass

            if not clicked_uia and _is_still_unsubmitted():
                self._send_hotkey("ctrl+enter")
                time.sleep(0.8)

        # 7. Chờ 3.0s để Copilot Agent bắt đầu sinh code và chụp ảnh sau khi gửi
        logger.info("Chờ 3.0s để GitHub Copilot Agent bắt đầu xử lý/sinh code...")
        time.sleep(3.0)

        after_file = log_dir / "vscode_prompt_submitted.png"
        self.capture_window_screenshot(after_file)
        logger.info(f"Đã chụp ảnh sau khi gửi lệnh lưu tại: {after_file}")

        self._static_complete_streak = 0
        # 8. Bật luồng nền xử lý tự động các hộp thoại xác nhận (Allow/Skip lệnh terminal hoặc thư mục ngoài)
        self._start_confirmation_watcher()

        logger.success("Đã hoàn tất submit prompt cho GitHub Copilot Agent!")
        return True

    def _start_confirmation_watcher(self) -> None:
        """Khởi chạy luồng nền nhẹ tự động bấm Skip nếu Copilot dừng chờ xác nhận lệnh ngoài/terminal."""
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
                        logger.debug(f"Confirmation watcher tick error: {ex}")
            finally:
                if com_initialized:
                    try:
                        import comtypes
                        comtypes.CoUninitialize()
                    except Exception:
                        pass

        self._watcher_thread = threading.Thread(target=_loop, daemon=True, name="vscode-confirm-watcher")
        self._watcher_thread.start()

    def _stop_confirmation_watcher(self) -> None:
        """Dừng luồng nền theo dõi hộp thoại xác nhận."""
        self._watcher_stop_event.set()
        if self._watcher_thread is not None and self._watcher_thread.is_alive():
            self._watcher_thread.join(timeout=2.0)
        self._watcher_thread = None

    # ------------------------------------------------------------------
    # 7. Phát hiện trạng thái bận của Copilot Agent
    # ------------------------------------------------------------------
    def _handle_pending_confirmation_if_any(self) -> bool:
        """Nếu Copilot Agent dừng chờ xác nhận (Allow / Allow Once / Skip), tự động bấm Skip để không bị treo."""
        try:
            hwnd = self.window.handle
            rect = win32gui.GetWindowRect(hwnd)
            w = max(rect[2] - rect[0], 1)
            h = max(rect[3] - rect[1], 1)
            root_win = self.window
            if threading.current_thread() is not threading.main_thread():
                root_win = Desktop(backend="uia").window(handle=hwnd).wrapper_object()
            btns = self._find_uia_elements(
                control_types=("Button", "SplitButton", "MenuItem"),
                name_keywords=("allow", "skip"),
                root_win=root_win,
            )
            has_allow = False
            skip_btn = None
            skip_exact = False
            for btn in btns:
                try:
                    brect = btn.rectangle()
                    if (
                        brect.left < rect[0] + int(w * 0.68)
                        or brect.top < rect[1] + int(h * 0.30)
                        or not btn.is_visible()
                        or not btn.is_enabled()
                    ):
                        continue
                    name = (btn.element_info.name or "").strip().lower()
                    if name == "allow" or name.startswith("allow ") or name.startswith("allow("):
                        has_allow = True
                    elif name == "skip" or name.startswith("skip(") or name.startswith("skip ("):
                        skip_btn = btn
                        skip_exact = True
                    elif not skip_exact and name.startswith("skip ") and name != "skip all":
                        skip_btn = btn
                except Exception:
                    continue

            if skip_btn is not None and (has_allow or skip_exact):
                logger.info(
                    f"Phát hiện Copilot Agent đang chờ xác nhận ('{skip_btn.element_info.name}') "
                    "-> tự động bấm Skip để tiếp tục/hoàn tất."
                )
                try:
                    skip_btn.click_input()
                except Exception:
                    br = skip_btn.rectangle()
                    cx = (br.left + br.right) // 2 - rect[0]
                    cy = (br.top + br.bottom) // 2 - rect[1]
                    self._click_client_coord(cx, cy)
                time.sleep(1.5)
                return True
        except Exception as e:
            logger.debug(f"Lỗi kiểm tra xác nhận của Copilot: {e}")
        return False

    def _has_stop_or_busy_ui_indicator(self) -> bool:
        """Kiểm tra UIA xem Copilot Agent có đang hiển thị nút Stop/Cancel ở khung chat phải hay không."""
        try:
            rect = win32gui.GetWindowRect(self.window.handle)
            w = max(rect[2] - rect[0], 1)
            h = max(rect[3] - rect[1], 1)
            btns = self._find_uia_elements(
                control_types=("Button",),
                name_keywords=("cancel", "stop"),
                max_nodes=800,
            )
            for btn in btns:
                try:
                    brect = btn.rectangle()
                    # Chỉ xét nút Cancel/Stop nằm trong khu vực ô nhập Copilot Chat (góc dưới phải)
                    # để tránh khớp nhầm nút 'Stop Sharing with Agent' của Simple Browser ở thanh trên!
                    if (
                        brect.left >= rect[0] + int(w * 0.72)
                        and brect.top >= rect[1] + int(h * 0.65)
                        and btn.is_visible()
                        and btn.is_enabled()
                    ):
                        name = (btn.element_info.name or "").strip().lower()
                        if any(excl in name for excl in ("sharing", "debug", "server", "task", "browser")):
                            continue
                        if (
                            name in ("cancel", "stop", "cancel request", "stop generating")
                            or name.startswith("cancel (")
                            or name.startswith("cancel request")
                            or name.startswith("stop ")
                        ):
                            logger.debug(f"VS Code UIA phát hiện nút dừng đang hoạt động: '{btn.element_info.name}'")
                            return True
                except Exception:
                    continue
        except Exception:
            pass
        return False

    def _has_idle_send_button(self) -> bool:
        """Kiểm tra nút Send ở góc dưới phải Copilot Chat có đang sẵn sàng (không còn nút Stop) hay không."""
        try:
            rect = win32gui.GetWindowRect(self.window.handle)
            w = max(rect[2] - rect[0], 1)
            h = max(rect[3] - rect[1], 1)
            btns = self._find_uia_elements(
                control_types=("Button",),
                name_keywords=("send",),
                max_nodes=800,
            )
            for btn in btns:
                try:
                    brect = btn.rectangle()
                    if (
                        brect.left >= rect[0] + int(w * 0.72)
                        and brect.top >= rect[1] + int(h * 0.72)
                        and btn.is_visible()
                    ):
                        name = (btn.element_info.name or "").strip().lower()
                        if name == "send" or name.startswith("send (") or name.startswith("send and "):
                            return True
                except Exception:
                    continue
        except Exception:
            pass
        return False

    def _all_core_web_files_ready(self) -> bool:
        """Kiểm tra xem cả 3 file cốt lõi index.html, style.css, script.js đã được sinh đầy đủ chưa."""
        if not self.workspace_dir:
            return False
        try:
            for fname in ("index.html", "style.css", "script.js"):
                fpath = self.workspace_dir / fname
                if not fpath.is_file() or fpath.stat().st_size < 80:
                    return False
            return True
        except Exception:
            return False

    def _has_keep_changes_button(self) -> bool:
        """Kiểm tra nút Keep / Accept của Copilot có đang hiển thị (chứng tỏ đã hoàn tất chỉnh sửa file)."""
        try:
            rect = win32gui.GetWindowRect(self.window.handle)
            w = max(rect[2] - rect[0], 1)
            btns = self._find_uia_elements(
                control_types=("Button",),
                name_keywords=("keep", "accept"),
                max_nodes=800,
            )
            for btn in btns:
                try:
                    brect = btn.rectangle()
                    if brect.left < rect[0] + int(w * 0.65) or not btn.is_visible() or not btn.is_enabled():
                        continue
                    name = (btn.element_info.name or "").strip().lower()
                    if (
                        name in ("keep", "keep all", "accept", "accept all", "keep changes")
                        or name.startswith("keep (")
                        or name.startswith("keep all")
                    ):
                        return True
                except Exception:
                    continue
        except Exception:
            pass
        return False

    def _measure_chat_visual_rms(self) -> float:
        """Đo biến thiên hình ảnh (RMS diff) trên khung phản hồi Copilot trong 1.2 giây."""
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
            crop_box = (int(w * 0.75), int(h * 0.10), w, int(h * 0.70))
            panel1 = im1.crop(crop_box)
            panel2 = im2.crop(crop_box)

            diff = ImageChops.difference(panel1, panel2)
            stat = ImageStat.Stat(diff)
            return float(sum(stat.rms) / max(len(stat.rms), 1))
        except Exception as e:
            logger.warning(f"Lỗi đo Visual RMS trên VS Code: {e}")
            return 0.0
        finally:
            if p1 is not None:
                p1.unlink(missing_ok=True)
            if p2 is not None:
                p2.unlink(missing_ok=True)

    def is_agent_busy(self) -> bool:
        """Phát hiện Copilot Agent đang suy luận/sinh code bằng kết hợp UIA và Visual RMS Diff."""
        ensure_interactive_desktop()
        if self.window is None:
            return False

        # 1. Xử lý nếu Copilot đang tạm dừng chờ bấm Allow/Skip lệnh terminal/browser kiểm thử
        if self._handle_pending_confirmation_if_any():
            self._static_complete_streak = 0
            return True

        # 2. Kiểm tra nút Cancel/Stop qua UIA (chỉ trong vùng Copilot Chat dưới phải)
        if self._has_stop_or_busy_ui_indicator():
            # Nếu cả 3 file index.html/style.css/script.js đã có đủ, nút Keep đã hiện
            # VÀ vùng Chat đứng im hoàn toàn (đang bị khựng ở hộp thoại xác nhận phụ như Open Browser / pwsh)
            if self._all_core_web_files_ready() and self._has_keep_changes_button():
                rms = self._measure_chat_visual_rms()
                if rms < 1.2:
                    self._static_complete_streak += 1
                    logger.info(
                        f"Copilot đã sinh đủ 3 file & hiện nút Keep, màn hình tĩnh (RMS={rms:.3f}) "
                        f"[{self._static_complete_streak}/3]."
                    )
                    if self._static_complete_streak >= 3:
                        logger.info(
                            "Xác nhận Copilot đã hoàn tất sinh code (chỉ đang chờ xác nhận công cụ phụ) -> kết thúc chờ!"
                        )
                        return False
                    return True
            self._static_complete_streak = 0
            return True

        # 3. Nếu đã hiện nút Send (không còn nút Cancel/Stop và không có xác nhận chờ) -> đã xong hẳn
        if self._has_idle_send_button():
            self._static_complete_streak = 0
            logger.debug("VS Code UIA xác nhận nút Send đã hiện lại (không còn nút Cancel/Stop) -> busy = False")
            return False

        # 4. Đo biến thiên hình ảnh trên vùng phản hồi Copilot
        rms = self._measure_chat_visual_rms()
        is_busy = rms > 0.8
        logger.debug(
            f"VS Code is_agent_busy: visual RMS diff = {rms:.3f} -> busy = {is_busy}"
        )
        return is_busy

    # ------------------------------------------------------------------
    # 8. Chấp nhận thay đổi (Keep / Accept) & Lưu toàn bộ file xuống đĩa
    # ------------------------------------------------------------------
    def accept_changes_if_any(self) -> bool:
        """Nhấn Keep / Accept (nếu xuất hiện) trong Copilot Agent và gửi Ctrl+S / Save All."""
        ensure_interactive_desktop()
        if self.window is None:
            return False

        logger.info("Đang kiểm tra và chấp nhận (Keep / Accept / Save All) các thay đổi trong VS Code...")
        self._stop_confirmation_watcher()
        try:
            try:
                self.window.set_focus()
            except Exception:
                pass
            time.sleep(0.3)

            rect = win32gui.GetWindowRect(self.window.handle)
            win_w = max(rect[2] - rect[0], 1)

            accepted_via_ui = False
            try:
                keep_btns = self._find_uia_elements(
                    control_types=("Button",),
                    name_keywords=("keep", "accept"),
                    max_nodes=800,
                )
                for btn in keep_btns:
                    try:
                        brect = btn.rectangle()
                        if brect.left < rect[0] + int(win_w * 0.50):
                            continue
                        name = (btn.element_info.name or "").strip().lower()
                        if (
                            name in ("keep", "keep all", "accept", "accept all", "keep changes", "accept all edits")
                            or name.startswith("keep (")
                            or name.startswith("keep all")
                            or name.startswith("accept all")
                        ):
                            if btn.is_visible() and btn.is_enabled():
                                btn.click_input()
                                accepted_via_ui = True
                                logger.info(f"Đã bấm nút chấp nhận thay đổi Copilot: '{btn.element_info.name}'.")
                                time.sleep(0.5)
                    except Exception:
                        continue
            except Exception as e:
                logger.debug(f"Không tìm thấy nút Keep/Accept qua UIA: {e}")

            if not accepted_via_ui:
                self._send_hotkey("ctrl+enter")
                time.sleep(0.3)

            # Lưu file hiện tại (Ctrl+S) và Lưu tất cả file (Ctrl+K, S)
            self._send_hotkey("ctrl+s")
            time.sleep(0.25)
            self._send_hotkey("ctrl+k")
            time.sleep(0.15)
            self._send_hotkey("s")
            time.sleep(0.5)

            logger.info("Đã hoàn tất tín hiệu Keep / Save All trong VS Code.")
            return True
        except Exception as e:
            logger.warning(f"Lỗi khi accept_changes_if_any trong VS Code: {e}")
            return False

    # ------------------------------------------------------------------
    # 9. Xuất cây UI Automation
    # ------------------------------------------------------------------
    def dump_ui_tree(self, output_file: Path, max_depth: int = 4, max_elements: int = 250) -> bool:
        """Xuất cấu trúc cây UI Automation của Visual Studio Code ra file text UTF-8."""
        ensure_interactive_desktop()
        if self.window is None:
            logger.error("Chưa kết nối tới cửa sổ VS Code để dump cây UI!")
            return False

        output_file.parent.mkdir(parents=True, exist_ok=True)
        logger.info(f"Bắt đầu dò cây giao diện UI của VS Code (max_depth={max_depth})...")

        lines: List[str] = ["UI AUTOMATION TREE DUMP - VSCODE"]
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

            logger.info(f"Đã xuất cây UI VS Code ({count[0]} phần tử) vào: {output_file}")
            return True
        except Exception as e:
            logger.error(f"Lỗi khi dump cây UI VS Code: {e}")
            return False

    # ------------------------------------------------------------------
    # 10. Đóng VS Code an toàn
    # ------------------------------------------------------------------
    def close_ide(self, timeout: float = 5.0) -> bool:
        """Đóng cửa sổ và tiến trình VS Code an toàn, sạch sẽ."""
        ensure_interactive_desktop()
        self._stop_confirmation_watcher()
        logger.info("Đang đóng cửa sổ Visual Studio Code an toàn...")
        closed = False

        # Nếu vẫn còn phiên Copilot đang chạy dở (nút Cancel), hủy trước khi đóng
        if self.window is not None:
            try:
                rect = win32gui.GetWindowRect(self.window.handle)
                w = max(rect[2] - rect[0], 1)
                for btn in self._find_uia_elements(control_types=("Button",), name_keywords=("cancel",)):
                    try:
                        brect = btn.rectangle()
                        name = (btn.element_info.name or "").strip().lower()
                        if brect.left >= rect[0] + int(w * 0.65) and (name == "cancel" or name.startswith("cancel (")):
                            if btn.is_visible() and btn.is_enabled():
                                btn.click_input()
                                time.sleep(0.4)
                                break
                    except Exception:
                        continue
            except Exception:
                pass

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
                logger.info("Tiến trình VS Code đã kết thúc.")
            except Exception:
                try:
                    self.process.kill()
                    closed = True
                except Exception:
                    pass

        self.window = None
        self.process = None
        return closed

