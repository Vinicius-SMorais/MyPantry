"""Constantes e caminhos do aplicativo."""
import os
import sys
from pathlib import Path

APP_NAME = "MyPantry"
TIMEZONE = "America/Sao_Paulo"      # fuso horário oficial de Brasília
ALERT_WEEKS_OPTIONS = (1, 2, 3, 4)  # opções de "perto de vencer" disponíveis na interface
ALERT_WEEKS_DEFAULT = 3             # padrão: 3 semanas (itens que vencem em até 21 dias aparecem em laranja)
NTP_SERVERS = ("a.st1.ntp.br", "b.st1.ntp.br", "pool.ntp.org")  # NTP.br primeiro


def resource_dir() -> Path:
    """Pasta com os arquivos do programa (funciona no código-fonte e dentro do .exe do PyInstaller)."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    """Pasta dos dados do usuário (separada dos arquivos do programa)."""
    override = os.environ.get("MYPANTRY_DATA_DIR")
    if override:
        base = Path(override)
    elif os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home())) / APP_NAME
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / APP_NAME
    base.mkdir(parents=True, exist_ok=True)
    return base


RESOURCES = resource_dir()
WEB_DIR = RESOURCES / "web"
ASSETS_DIR = RESOURCES / "assets"
ICONS_DIR = ASSETS_DIR / "icons"
APP_ICON = ASSETS_DIR / "icon.ico"
DATA_FILE = data_dir() / "despensa.json"   # ÚNICO arquivo JSON com toda a despensa
