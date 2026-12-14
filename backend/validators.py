"""Validação e normalização dos dados de um produto."""
from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime

MAX_NAME = 60
MAX_QTY = 9999
MIN_YEAR, MAX_YEAR = 2000, 2100
LOCAIS = ("armario", "geladeira", "freezer")   # onde o produto fica guardado


def normalize_name(name: str) -> str:
    """Chave para comparar nomes: ignora maiúsculas/minúsculas, acentos e espaços repetidos.
    'ArRoZ', 'arroz' e ' Arroz  ' resultam todos em 'arroz'."""
    name = unicodedata.normalize("NFKD", name or "")
    name = "".join(c for c in name if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", name).strip().casefold()


def clean_name(name: str) -> str:
    return re.sub(r"\s+", " ", (name or "")).strip()


def parse_date(text: str) -> date:
    """Converte 'DD/MM/AAAA' em date. Levanta ValueError se não for uma data real
    (ex.: 52/23/2026, 31/02/2026)."""
    text = (text or "").strip()
    if not re.fullmatch(r"\d{2}/\d{2}/\d{4}", text):
        raise ValueError("Use o formato DD/MM/AAAA.")
    try:
        d = datetime.strptime(text, "%d/%m/%Y").date()
    except ValueError:
        raise ValueError("Essa data não existe no calendário.") from None
    if not MIN_YEAR <= d.year <= MAX_YEAR:
        raise ValueError(f"O ano deve estar entre {MIN_YEAR} e {MAX_YEAR}.")
    return d


def _positive_int(value, nome: str) -> int:
    """Inteiro entre 1 e MAX_QTY. `nome` é usado nas mensagens (ex.: 'a quantidade')."""
    cap = nome[0].upper() + nome[1:]
    if isinstance(value, bool):
        raise ValueError(f"Informe {nome} válida.")
    if isinstance(value, float):
        if not value.is_integer():
            raise ValueError(f"{cap} deve ser um número inteiro.")
        value = int(value)
    if isinstance(value, str):
        value = value.strip()
        if value == "":
            raise ValueError(f"Informe {nome}.")
        if not re.fullmatch(r"-?\d+", value):
            raise ValueError(f"{cap} deve ser um número inteiro.")
        value = int(value)
    if value is None:
        raise ValueError(f"Informe {nome}.")
    if value <= 0:
        raise ValueError(f"{cap} deve ser maior que zero.")
    if value > MAX_QTY:
        raise ValueError(f"O máximo para {nome} é {MAX_QTY}.")
    return int(value)


def parse_quantity(value) -> int:
    """Quantidade inteira maior que zero."""
    return _positive_int(value, "a quantidade")


def parse_local(value) -> str:
    if value not in LOCAIS:
        raise ValueError("Escolha onde o produto fica guardado.")
    return value


def validate_item(nome, validade, quantidade, existing_items, ignore_id=None, local=None, ideal=None):
    """Valida os três campos. Retorna (dados_limpos, erros). `erros` é um dict campo->mensagem."""
    errors: dict[str, str] = {}
    data: dict = {}

    n = clean_name(nome)
    if not n:
        errors["nome"] = "Informe o nome do produto."
    elif len(n) > MAX_NAME:
        errors["nome"] = f"O nome pode ter no máximo {MAX_NAME} caracteres."
    else:
        key = normalize_name(n)
        dup = next((i for i in existing_items
                    if i["id"] != ignore_id and normalize_name(i["nome"]) == key), None)
        if dup:
            errors["nome"] = f"“{dup['nome']}” já está na despensa."
        else:
            data["nome"] = n

    try:
        data["validade"] = parse_date(validade).isoformat()
    except ValueError as e:
        errors["validade"] = str(e)

    try:
        data["quantidade"] = parse_quantity(quantidade)
    except ValueError as e:
        errors["quantidade"] = str(e)

    try:
        data["local"] = parse_local(local)
    except ValueError as e:
        errors["local"] = str(e)

    # Quantidade ideal: se ficar em branco, assume a própria quantidade informada.
    if ideal is None or str(ideal).strip() == "":
        if "quantidade" in data:
            data["ideal"] = data["quantidade"]
    else:
        try:
            data["ideal"] = _positive_int(ideal, "a quantidade ideal")
        except ValueError as e:
            errors["ideal"] = str(e)

    return data, errors
