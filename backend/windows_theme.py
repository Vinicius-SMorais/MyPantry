"""Pinta a barra de título do Windows com as cores do MyPantry (tema escuro).

Usa a API DWM do Windows via ctypes. Funciona no Windows 11 (cor personalizada) e, em parte,
no Windows 10 (apenas barra escura). Em qualquer falha ou outro sistema, não faz nada.
"""
from __future__ import annotations

import sys

DWMWA_USE_IMMERSIVE_DARK_MODE = 20      # 19 em builds antigas do Windows 10
DWMWA_BORDER_COLOR = 34                 # Windows 11
DWMWA_CAPTION_COLOR = 35                # Windows 11
DWMWA_TEXT_COLOR = 36                   # Windows 11


def _colorref(hex_color: str) -> int:
    """'#rrggbb' -> COLORREF (0x00BBGGRR)."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (b << 16) | (g << 8) | r


def apply_dark_titlebar(title: str, caption="#15141a", text="#f3f1f8", border="#2a2832") -> None:
    if sys.platform != "win32":
        return
    try:
        import ctypes
        from ctypes import wintypes

        user32, dwm = ctypes.windll.user32, ctypes.windll.dwmapi
        user32.FindWindowW.restype = wintypes.HWND
        hwnd = user32.FindWindowW(None, title)
        if not hwnd:
            return

        def set_attr(attr: int, value: int) -> None:
            v = ctypes.c_int(value)
            dwm.DwmSetWindowAttribute(wintypes.HWND(hwnd), ctypes.c_uint(attr), ctypes.byref(v), ctypes.sizeof(v))

        set_attr(DWMWA_USE_IMMERSIVE_DARK_MODE, 1)
        set_attr(DWMWA_CAPTION_COLOR, _colorref(caption))
        set_attr(DWMWA_TEXT_COLOR, _colorref(text))
        set_attr(DWMWA_BORDER_COLOR, _colorref(border))
    except Exception:
        pass            # visual apenas: nunca deve impedir o app de abrir
