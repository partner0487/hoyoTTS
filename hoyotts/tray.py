"""右下角系統匣圖示（直接用 Win32 API，不另外裝套件）。

左鍵：顯示主視窗；右鍵：選單。在自己的執行緒跑訊息迴圈，選單動作用 callback 交給呼叫端
（呼叫端要自己切回 Tk 的執行緒）。
"""

from __future__ import annotations

import ctypes
import threading
from ctypes import wintypes
from typing import Callable

user32 = ctypes.WinDLL("user32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

WM_DESTROY, WM_CLOSE, WM_COMMAND = 0x0002, 0x0010, 0x0111
WM_LBUTTONUP, WM_RBUTTONUP, WM_LBUTTONDBLCLK = 0x0202, 0x0205, 0x0203
WM_APP_TRAY = 0x8000 + 20
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP = 1, 2, 4
IMAGE_ICON, LR_LOADFROMFILE, LR_DEFAULTSIZE = 1, 0x10, 0x40
MF_STRING, MF_SEPARATOR, MF_CHECKED, MF_GRAYED = 0, 0x800, 0x8, 0x1
TPM_RIGHTBUTTON, TPM_RETURNCMD, TPM_NONOTIFY = 0x2, 0x100, 0x80
MSGFLT_ALLOW = 1


class GUID(ctypes.Structure):
    _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16), ("d", ctypes.c_ubyte * 8)]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT),
                ("uFlags", wintypes.UINT), ("uCallbackMessage", wintypes.UINT), ("hIcon", wintypes.HICON),
                ("szTip", wintypes.WCHAR * 128), ("dwState", wintypes.DWORD), ("dwStateMask", wintypes.DWORD),
                ("szInfo", wintypes.WCHAR * 256), ("uVersion", wintypes.UINT), ("szInfoTitle", wintypes.WCHAR * 64),
                ("dwInfoFlags", wintypes.DWORD), ("guidItem", GUID), ("hBalloonIcon", wintypes.HICON)]


class WNDCLASSW(ctypes.Structure):
    _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON),
                ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH), ("lpszMenuName", wintypes.LPCWSTR),
                ("lpszClassName", wintypes.LPCWSTR)]


user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.CreateWindowExW.restype = wintypes.HWND
user32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                                   ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                   wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
user32.LoadImageW.restype = wintypes.HANDLE
user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int,
                              wintypes.UINT]
user32.CreatePopupMenu.restype = wintypes.HMENU
user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
user32.TrackPopupMenu.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                  wintypes.HWND, wintypes.LPVOID]
user32.SetMenuDefaultItem.argtypes = [wintypes.HMENU, wintypes.UINT, wintypes.UINT]
user32.DestroyMenu.argtypes = [wintypes.HMENU]
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.ChangeWindowMessageFilterEx.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.DWORD, wintypes.LPVOID]
shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE

# 選單項目：(id, 文字) 或 None（分隔線）。文字可以是函式，每次打開選單時重新算（例如「暫停／繼續」）
MenuItem = tuple[int, "str | Callable[[], str]"] | None


class TrayIcon:
    def __init__(self, tip: str, ico_path: str, on_click: Callable[[], None],
                 menu: list[MenuItem], on_menu: Callable[[int], None], default_id: int | None = None,
                 icon_size: int = 16):
        self.tip, self.ico_path, self.icon_size = tip, ico_path, icon_size
        self.on_click, self.menu, self.on_menu, self.default_id = on_click, menu, on_menu, default_id
        self.hwnd = None
        self._ready = threading.Event()
        self._thread = threading.Thread(target=self._run, name="tray", daemon=True)

    def start(self) -> bool:
        self._thread.start()
        self._ready.wait(5)
        return bool(self.hwnd)

    def stop(self) -> None:
        if self.hwnd:
            user32.PostMessageW(self.hwnd, WM_CLOSE, 0, 0)
            self._thread.join(3)

    # ---- 訊息迴圈執行緒 ----
    def _nid(self) -> NOTIFYICONDATAW:
        nid = NOTIFYICONDATAW(cbSize=ctypes.sizeof(NOTIFYICONDATAW), hWnd=self.hwnd, uID=1,
                              uFlags=NIF_MESSAGE | NIF_ICON | NIF_TIP, uCallbackMessage=WM_APP_TRAY,
                              hIcon=self._hicon)
        nid.szTip = self.tip[:127]
        return nid

    def _add(self) -> None:
        shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(self._nid()))

    def _show_menu(self) -> None:
        h = user32.CreatePopupMenu()
        for item in self.menu:
            if item is None:
                user32.AppendMenuW(h, MF_SEPARATOR, 0, None)
            else:
                mid, text = item
                user32.AppendMenuW(h, MF_STRING, mid, text() if callable(text) else text)
        if self.default_id is not None:
            user32.SetMenuDefaultItem(h, self.default_id, 0)
        pt = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        user32.SetForegroundWindow(self.hwnd)  # 不先設前景，點選單外面時選單不會關
        cmd = user32.TrackPopupMenu(h, TPM_RIGHTBUTTON | TPM_RETURNCMD | TPM_NONOTIFY, pt.x, pt.y, 0, self.hwnd, None)
        user32.PostMessageW(self.hwnd, 0, 0, 0)
        user32.DestroyMenu(h)
        if cmd:
            self.on_menu(cmd)

    def _run(self) -> None:
        hinst = kernel32.GetModuleHandleW(None)
        taskbar_created = user32.RegisterWindowMessageW("TaskbarCreated")

        def proc(hwnd, msg, wp, lp):
            try:
                if msg == WM_APP_TRAY:
                    if lp in (WM_LBUTTONUP, WM_LBUTTONDBLCLK):
                        self.on_click()
                    elif lp == WM_RBUTTONUP:
                        self._show_menu()
                    return 0
                if msg == taskbar_created:  # 檔案總管重新啟動：圖示要重新加
                    self._add()
                    return 0
                if msg == WM_CLOSE:
                    shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self._nid()))
                    user32.DestroyWindow(hwnd)
                    return 0
                if msg == WM_DESTROY:
                    user32.PostQuitMessage(0)
                    return 0
            except Exception:
                pass
            return user32.DefWindowProcW(hwnd, msg, wp, lp)

        self._proc = WNDPROC(proc)  # 留著參考，不然會被回收
        wc = WNDCLASSW(lpfnWndProc=self._proc, hInstance=hinst, lpszClassName="hoyoTTSTray")
        user32.RegisterClassW(ctypes.byref(wc))
        self.hwnd = user32.CreateWindowExW(0, "hoyoTTSTray", "hoyoTTS tray", 0, 0, 0, 0, 0, None, None, hinst, None)
        if not self.hwnd:
            self._ready.set()
            return
        # 以系統管理員身分執行時，工作列（一般權限）送來的訊息會被 UIPI 擋掉，要明確允許
        for m in (WM_APP_TRAY, taskbar_created, WM_COMMAND):
            user32.ChangeWindowMessageFilterEx(self.hwnd, m, MSGFLT_ALLOW, None)
        # 直接挑 ico 裡剛好系統匣大小的那張（16px×縮放），不讓系統縮放
        self._hicon = user32.LoadImageW(None, self.ico_path, IMAGE_ICON, self.icon_size, self.icon_size,
                                        LR_LOADFROMFILE)
        self._add()
        self._ready.set()
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
        self.hwnd = None
