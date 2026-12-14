"""API exposta ao JavaScript (window.pywebview.api.*)."""
from __future__ import annotations

from datetime import date

from . import clock
from .config import ALERT_WEEKS_OPTIONS, ASSETS_DIR, ICONS_DIR
from .storage import PantryStorage
from .validators import validate_item


class Api:
    def __init__(self):
        # Atributos com "_" NÃO são expostos ao JavaScript (o pywebview só varre os públicos).
        self._storage = PantryStorage()
        self._window = None             # definido pelo main.py (privado: o pywebview ignora nomes com "_")

    # ---------- helpers ----------
    @property
    def _weeks(self) -> int:
        return self._storage.config["semanas_alerta"]

    def _decorate(self, item: dict, today: date) -> dict:
        days = (date.fromisoformat(item["validade"]) - today).days
        if days < 0:
            status = "vencido"
        elif days <= self._weeks * 7:
            status = "atencao"
        else:
            status = "ok"
        # "quase acabando": restou 1/3 (ou menos) da quantidade ideal
        acabando = item["quantidade"] * 3 <= item["ideal"]
        return {**item, "dias": days, "status": status, "acabando": acabando}

    def _lista(self, items: list[dict]) -> list[dict]:
        """Sua lista: vencidos, quase acabando (itens da despensa) e acabou (fora da despensa)."""
        out = []
        for i in items:
            if i["status"] == "vencido" or i["acabando"]:
                out.append({"tipo": "vencido" if i["status"] == "vencido" else "acabando",
                            "id": i["id"], "nome": i["nome"], "quantidade": i["quantidade"],
                            "ideal": i["ideal"], "local": i["local"], "validade": i["validade"],
                            "dias": i["dias"], "vencido": i["status"] == "vencido",
                            "acabando": i["acabando"]})
        for f in self._storage.falta:
            out.append({"tipo": "acabou", **f})

        def key(e):
            if e["tipo"] == "vencido":
                return (0, e["dias"], e["nome"].casefold())
            if e["tipo"] == "acabou":
                return (1, 0, e["nome"].casefold())
            return (2, e["quantidade"] / e["ideal"], e["nome"].casefold())
        return sorted(out, key=key)

    def _state(self) -> dict:
        today = clock.today()
        items = sorted((self._decorate(i, today) for i in self._storage.items),
                       key=lambda i: i["nome"].casefold())
        alerts = sorted((i for i in items if i["status"] != "ok"), key=lambda i: i["dias"])
        return {"hoje": today.isoformat(), "itens": items, "alertas": alerts,
                "lista": self._lista(items), "semanas_alerta": self._weeks,
                "opcoes_semanas": list(ALERT_WEEKS_OPTIONS)}

    # ---------- métodos chamados pelo front-end ----------
    def get_state(self):
        return self._state()

    def get_icons(self):
        """Devolve os SVGs da pasta assets/icons para o front-end embutir inline."""
        icons = {p.stem: p.read_text(encoding="utf-8") for p in ICONS_DIR.glob("*.svg")}
        logo = ASSETS_DIR / "icon.svg"
        icons["logo"] = logo.read_text(encoding="utf-8") if logo.exists() else ""
        return icons

    def add_item(self, nome, validade, quantidade, local=None, ideal=None):
        data, errors = validate_item(nome, validade, quantidade, self._storage.items,
                                     local=local, ideal=ideal)
        if errors:
            return {"ok": False, "errors": errors}
        self._storage.add(**data)
        return {"ok": True, "state": self._state()}

    def update_item(self, item_id, nome, validade, quantidade, local=None, ideal=None):
        data, errors = validate_item(nome, validade, quantidade, self._storage.items,
                                     ignore_id=item_id, local=local, ideal=ideal)
        if errors:
            return {"ok": False, "errors": errors}
        if not self._storage.update(item_id, **data):
            return {"ok": False, "errors": {"nome": "Item não encontrado."}}
        return {"ok": True, "state": self._state()}

    def remove_items(self, ids):
        removed = self._storage.remove(ids or [])
        return {"ok": True, "removed": removed, "state": self._state()}

    def adjust_quantity(self, item_id, delta):
        """Botões + e − do cartão. Ao chegar a zero o item vira 'acabou' em Sua lista."""
        if delta not in (1, -1):
            return {"ok": False}
        result, item = self._storage.adjust(item_id, delta, clock.today().isoformat())
        if result is None:
            return {"ok": False}
        return {"ok": True, "acabou": result == "acabou", "nome": item["nome"], "state": self._state()}

    def dismiss_falta(self, falta_id):
        """Tira um produto 'acabou' de Sua lista (sem cadastrá-lo de novo)."""
        self._storage.dismiss_falta(falta_id)
        return {"ok": True, "state": self._state()}

    def set_alert_weeks(self, weeks):
        """Define o critério de 'perto de vencer' (1 a 4 semanas)."""
        try:
            weeks = int(weeks)
        except (TypeError, ValueError):
            return {"ok": False}
        if weeks not in ALERT_WEEKS_OPTIONS:
            return {"ok": False}
        self._storage.set_alert_weeks(weeks)
        return {"ok": True, "state": self._state()}

    def toggle_fullscreen(self):
        if self._window is not None:
            self._window.toggle_fullscreen()
        return True
