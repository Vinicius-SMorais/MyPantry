"""MyPantry — ponto de entrada. Execute:  python main.py"""
import sys
import traceback

from backend.config import APP_ICON, APP_NAME, WEB_DIR, data_dir


def _report_crash():
    """No .exe (sem console) os erros ficam invisíveis: grava em erro.log e avisa o usuário."""
    log = data_dir() / "erro.log"
    try:
        log.write_text(traceback.format_exc(), encoding="utf-8")
    except OSError:
        pass
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(
                0, f"O MyPantry encontrou um erro ao iniciar.\n\nDetalhes salvos em:\n{log}", APP_NAME, 0x10)
        except Exception:
            pass


def main():
    # Em outro computador o WebView2 pode não existir: avisa em vez de falhar em silêncio.
    from backend.webview2 import ensure_installed
    if not ensure_installed(APP_NAME):
        return

    import webview
    from backend.api import Api

    api = Api()
    window = webview.create_window(
        APP_NAME,
        url=str(WEB_DIR / "index.html"),
        js_api=api,
        width=1280,
        height=800,
        min_size=(960, 600),
        background_color="#15141a",
        text_select=False,
    )
    api._window = window

    def on_shown():
        # barra de título escura, combinando com o app (só tem efeito no Windows)
        from backend.windows_theme import apply_dark_titlebar
        apply_dark_titlebar(APP_NAME)

    window.events.shown += on_shown
    # Perfil do navegador interno em pasta fixa (evita sobras/travas de pastas temporárias entre execuções)
    # No Windows força o motor do Edge (evita cair no antigo Internet Explorer, que não roda a interface)
    gui = "edgechromium" if sys.platform == "win32" else None
    webview.start(gui=gui, private_mode=False, storage_path=str(data_dir() / "webview"))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        _report_crash()
        raise
