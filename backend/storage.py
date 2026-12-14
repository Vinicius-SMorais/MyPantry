"""Persistência: toda a despensa fica em UM único arquivo JSON."""
from __future__ import annotations

import json
import os
import shutil
import threading
import uuid
from pathlib import Path

from .config import ALERT_WEEKS_DEFAULT, ALERT_WEEKS_OPTIONS, DATA_FILE
from .validators import LOCAIS, MAX_QTY, normalize_name

SCHEMA_VERSION = 2
_REQUIRED = {"id", "nome", "validade", "quantidade"}


class PantryStorage:
    def __init__(self, path: Path = DATA_FILE):
        self.path = Path(path)
        self._lock = threading.Lock()
        self.config: dict = {"semanas_alerta": ALERT_WEEKS_DEFAULT}
        self.falta: list[dict] = []          # produtos que acabaram (aparecem em "Sua lista")
        self.items: list[dict] = self._load()

    # ---------- leitura/escrita ----------
    def _load(self) -> list[dict]:
        if not self.path.exists():
            return []
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            items = raw["items"] if isinstance(raw, dict) else raw
            if isinstance(raw, dict):
                weeks = (raw.get("config") or {}).get("semanas_alerta")
                if weeks in ALERT_WEEKS_OPTIONS:
                    self.config["semanas_alerta"] = weeks
                self.falta = [self._clean_falta(f) for f in raw.get("falta", [])
                              if isinstance(f, dict) and {"id", "nome"} <= set(f)]
            return [self._migrate(i) for i in items if isinstance(i, dict) and _REQUIRED <= set(i)]
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            # arquivo corrompido: guarda uma cópia e começa vazio, sem travar o app
            try:
                shutil.copy2(self.path, self.path.with_suffix(".corrompido.json"))
            except OSError:
                pass
            return []

    @staticmethod
    def _migrate(item: dict) -> dict:
        """Arquivos de versões antigas não tinham local nem quantidade ideal."""
        if item.get("local") not in LOCAIS:
            item["local"] = "armario"
        ideal = item.get("ideal")
        item["ideal"] = ideal if isinstance(ideal, int) and ideal > 0 else item["quantidade"]
        return item

    @staticmethod
    def _clean_falta(f: dict) -> dict:
        ideal = f.get("ideal")
        return {"id": f["id"], "nome": f["nome"],
                "ideal": ideal if isinstance(ideal, int) and ideal > 0 else 1,
                "local": f.get("local") if f.get("local") in LOCAIS else "armario",
                "desde": f.get("desde", "")}

    def _save(self) -> None:
        payload = {"version": SCHEMA_VERSION, "config": self.config, "items": self.items, "falta": self.falta}
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)     # troca atômica: nunca deixa o JSON pela metade

    # ---------- lista "acabou" ----------
    def _drop_falta(self, nome: str) -> None:
        key = normalize_name(nome)
        self.falta = [f for f in self.falta if normalize_name(f["nome"]) != key]

    def _to_falta(self, item: dict, since: str) -> None:
        self._drop_falta(item["nome"])
        self.falta.append({"id": uuid.uuid4().hex, "nome": item["nome"], "ideal": item["ideal"],
                           "local": item["local"], "desde": since})

    # ---------- operações ----------
    def set_alert_weeks(self, weeks: int) -> None:
        with self._lock:
            self.config["semanas_alerta"] = weeks
            self._save()

    def add(self, nome: str, validade: str, quantidade: int, local: str, ideal: int) -> dict:
        with self._lock:
            item = {"id": uuid.uuid4().hex, "nome": nome, "validade": validade,
                    "quantidade": quantidade, "local": local, "ideal": ideal}
            self.items.append(item)
            self._drop_falta(nome)         # voltou para a despensa: sai da lista de "acabou"
            self._save()
            return item

    def update(self, item_id: str, nome: str, validade: str, quantidade: int, local: str, ideal: int) -> bool:
        with self._lock:
            for i in self.items:
                if i["id"] == item_id:
                    i.update(nome=nome, validade=validade, quantidade=quantidade, local=local, ideal=ideal)
                    self._drop_falta(nome)
                    self._save()
                    return True
            return False

    def remove(self, ids) -> int:
        """Exclui da despensa de vez. Não vai para Sua lista (isso só acontece ao zerar a quantidade)."""
        ids = set(ids)
        with self._lock:
            gone = [i for i in self.items if i["id"] in ids]
            if not gone:
                return 0
            self.items = [i for i in self.items if i["id"] not in ids]
            self._save()
            return len(gone)

    def adjust(self, item_id: str, delta: int, since: str):
        """Soma/subtrai da quantidade. Se chegar a zero, o item sai da despensa e vira 'acabou'.
        Retorna (resultado, item) com resultado 'ok', 'acabou' ou None (item inexistente)."""
        with self._lock:
            for it in self.items:
                if it["id"] == item_id:
                    new = it["quantidade"] + delta
                    if new <= 0:
                        self.items.remove(it)
                        self._to_falta(it, since)
                        self._save()
                        return "acabou", it
                    it["quantidade"] = min(new, MAX_QTY)
                    self._save()
                    return "ok", it
            return None, None

    def dismiss_falta(self, falta_id: str) -> bool:
        with self._lock:
            before = len(self.falta)
            self.falta = [f for f in self.falta if f["id"] != falta_id]
            if len(self.falta) != before:
                self._save()
                return True
            return False
