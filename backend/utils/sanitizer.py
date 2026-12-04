"""Funções utilitárias de limpeza e padronização de dados."""

import re
import unicodedata

import pandas as pd


def normalizar_texto(texto) -> str:
    """Remove acentos, espaços extras e converte para minúsculas."""
    if texto is None or pd.isna(texto):
        return ""
    sem_acento = "".join(
        ch for ch in unicodedata.normalize("NFKD", str(texto).strip())
        if not unicodedata.combining(ch)
    )
    return " ".join(sem_acento.lower().split())


def limpar_digitos(valor) -> str:
    """Mantém apenas dígitos numéricos de uma string."""
    if valor is None or pd.isna(valor):
        return ""
    return re.sub(r"\D", "", str(valor))


def para_float(valor, casas: int = 2) -> float | None:
    """Converte valor (aceitando vírgula decimal) para float arredondado, ou None."""
    if valor is None or pd.isna(valor):
        return None
    texto = str(valor).strip().replace(",", ".")
    if not texto:
        return None
    return round(float(texto), casas)


def para_int(valor) -> int | None:
    """Converte valor para int, retornando None se vazio ou nulo."""
    if valor is None or pd.isna(valor):
        return None
    texto = str(valor).strip()
    if not texto:
        return None
    return int(float(texto.replace(",", ".")))
