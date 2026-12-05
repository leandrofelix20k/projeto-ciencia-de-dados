"""Extrator de dados climáticos mensais das capitais a partir de arquivo CSV."""

import logging
from pathlib import Path

import pandas as pd

from backend.etl.loaders.loader_clima import LoaderClima
from backend.utils.logger import configurar_logging
from backend.utils.sanitizer import normalizar_texto, para_float

# Parâmetro de entrada
RAIZ_PROJETO = Path(__file__).resolve().parents[3]
ARQUIVO_CSV = RAIZ_PROJETO / "arquivos" / "clima_mensal_tratados.csv"

logger = logging.getLogger(__name__)


def executar(caminho_csv=ARQUIVO_CSV):
    caminho_csv = Path(caminho_csv)
    if not caminho_csv.exists():
        raise FileNotFoundError(f"Arquivo CSV não encontrado: {caminho_csv}")

    loader = LoaderClima()
    mapa_capitais = loader.carregar_mapa_capitais_por_nome()
    if not mapa_capitais:
        logger.warning("Nenhuma capital encontrada em core.tb_capital.")
        return 0

    logger.info("Lendo dados climáticos de '%s'...", caminho_csv.name)
    df = pd.read_csv(caminho_csv, sep=";", decimal=",")

    registros = []
    ignoradas = 0

    for _, row in df.iterrows():
        nome_capital = str(row["capital"]).strip()
        cod_ibge = mapa_capitais.get(normalizar_texto(nome_capital))
        if not cod_ibge:
            logger.warning("Capital não encontrada em core.tb_capital: '%s'", nome_capital)
            ignoradas += 1
            continue

        ano_str, mes_str = str(row["mes"]).strip().split("-")
        registros.append(
            (
                cod_ibge,
                int(ano_str),
                int(mes_str),
                para_float(row["chuva_mm"]),
                para_float(row["temp_media"]),
                bool(row["imputado_chuva"]),
                bool(row["imputado_temp"]),
            )
        )

    if ignoradas:
        logger.warning("%d linhas ignoradas por capital não mapeada.", ignoradas)

    return loader.carregar_clima_mensal(registros)


if __name__ == "__main__":
    configurar_logging()
    executar()
