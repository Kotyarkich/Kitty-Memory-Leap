# -*- coding: utf-8 -*-
"""Режим оверлея поверх рабочего стола (только Windows). Пиксели цвета KEY_COLOR прозрачны
и пропускают клики. Любая ошибка -> тихий откат в обычное окно."""
import os
import sys

from .config import KEY_COLOR


def is_windows():
    return sys.platform.startswith("win")


def dpi_aware():
    if not is_windows():
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def screen_size():
    try:
        import ctypes
        u = ctypes.windll.user32
        return u.GetSystemMetrics(0), u.GetSystemMetrics(1)
    except Exception:
        return 1920, 1080


def prepare_position():
    os.environ["SDL_VIDEO_WINDOW_POS"] = "0,0"


def apply(pg):
    """Делает окно слоистым (colorkey) и поверх всех. True — получилось."""
    if not is_windows():
        return False
    try:
        import ctypes
        hwnd = pg.display.get_wm_info()["window"]
        u = ctypes.windll.user32
        GWL_EXSTYLE, WS_EX_LAYERED, LWA_COLORKEY = -20, 0x80000, 0x1
        ex = u.GetWindowLongW(hwnd, GWL_EXSTYLE)
        u.SetWindowLongW(hwnd, GWL_EXSTYLE, ex | WS_EX_LAYERED)
        r, g, b = KEY_COLOR
        u.SetLayeredWindowAttributes(hwnd, r | (g << 8) | (b << 16), 0, LWA_COLORKEY)
        HWND_TOPMOST, SWP = -1, 0x0001 | 0x0002 | 0x0040
        u.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP)
        return True
    except Exception:
        return False


def hotkey_quit():
    """Глобальный аварийный выход: F12 (работает даже без фокуса)."""
    try:
        import ctypes
        return bool(ctypes.windll.user32.GetAsyncKeyState(0x7B) & 0x8000)
    except Exception:
        return False
