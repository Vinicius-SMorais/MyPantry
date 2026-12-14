"""
Hora real do Brasil.

- Usa `zoneinfo` + `tzdata` (fuso America/Sao_Paulo), independente do fuso configurado no Windows.
- Opcionalmente consulta um servidor NTP (NTP.br) via `ntplib` para corrigir um relógio do PC
  errado. Se estiver sem internet, usa o relógio do sistema já convertido para Brasília.
"""
from __future__ import annotations

import time
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .config import NTP_SERVERS, TIMEZONE

try:                                   # dependência opcional
    import ntplib
except ImportError:                    # pragma: no cover
    ntplib = None

BRT = ZoneInfo(TIMEZONE)
_offset = timedelta(0)                 # correção entre o relógio do PC e o NTP
_last_sync = 0.0
_SYNC_EVERY = 6 * 3600                 # reconsulta o NTP a cada 6 horas


def _sync() -> None:
    global _offset, _last_sync
    _last_sync = time.time()           # evita tentar de novo a cada chamada se estiver offline
    if ntplib is None:
        return
    client = ntplib.NTPClient()
    for server in NTP_SERVERS:
        try:
            resp = client.request(server, version=3, timeout=2)
            _offset = timedelta(seconds=resp.offset)
            return
        except Exception:
            continue


def now() -> datetime:
    """Data/hora atual em Brasília."""
    if time.time() - _last_sync > _SYNC_EVERY:
        _sync()
    return (datetime.now(timezone.utc) + _offset).astimezone(BRT)


def today() -> date:
    """Data de hoje em Brasília."""
    return now().date()
