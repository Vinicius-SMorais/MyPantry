"""Verifica se o Microsoft Edge WebView2 Runtime está instalado (Windows).

É ele que desenha a interface do MyPantry. No Windows 11 já vem instalado; em alguns Windows 10
pode faltar. Sem ele o app não abre (ou abre em branco), então avisamos o usuário com clareza.
"""
from __future__ import annotations

import sys

DOWNLOAD_URL = "https://go.microsoft.com/fwlink/p/?LinkId=2124703"      # instalador oficial (Evergreen Bootstrapper)
_CLIENT = r"Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"


def is_installed() -> bool:
    if sys.platform != "win32":
        return True
    try:
        import winreg
    except ImportError:
        return True
    places = [
        (winreg.HKEY_LOCAL_MACHINE, _CLIENT, winreg.KEY_WOW64_32KEY),
        (winreg.HKEY_LOCAL_MACHINE, _CLIENT, winreg.KEY_WOW64_64KEY),
        (winreg.HKEY_CURRENT_USER, _CLIENT, 0),
    ]
    for root, path, flag in places:
        try:
            with winreg.OpenKey(root, path, 0, winreg.KEY_READ | flag) as key:
                version, _ = winreg.QueryValueEx(key, "pv")
                if version and version != "0.0.0.0":
                    return True
        except OSError:
            continue
    return False


def ensure_installed(app_name: str) -> bool:
    """Retorna True se pode seguir. Se faltar, explica e oferece abrir a página de download."""
    if is_installed():
        return True
    try:
        import ctypes
        import os
        MB_YESNO, MB_ICONWARNING, IDYES = 0x4, 0x30, 6
        msg = (f"O {app_name} precisa do componente “Microsoft Edge WebView2 Runtime” para funcionar, "
               "e ele não foi encontrado neste computador.\n\n"
               "Deseja abrir a página de download agora?\n"
               "(Depois de instalar, abra o MyPantry novamente.)")
        if ctypes.windll.user32.MessageBoxW(0, msg, app_name, MB_YESNO | MB_ICONWARNING) == IDYES:
            os.startfile(DOWNLOAD_URL)
    except Exception:
        pass
    return False
