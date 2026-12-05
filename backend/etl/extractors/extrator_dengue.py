"""Extrator de casos semanais de dengue nas capitais a partir de arquivo CSV."""

import logging
from pathlib import Path

import pandas as pd

from backend.etl.loaders.loader_dengue import LoaderDengue
from backend.utils.logger import configurar_logging
from backend.utils.sanitizer import limpar_digitos, para_int

# Parâmetro de entrada
RAIZ_PROJETO = Path(__file__).resolve().parents[3]
ARQUIVO_CSV = RAIZ_PROJETO / "arquivos" / "casos_dengue_capitais_2022_2026_tratados.csv"

logger = logging.getLogger(__name__)


def executar(caminho_csv=ARQUIVO_CSV):
    caminho_csv = Path(caminho_csv)
    if not caminho_csv.exists():
        raise FileNotFoundError(f"Arquivo CSV não encontrado: {caminho_csv}")

    loader = LoaderDengue()
    capitais_validas = loader.carregar_codigos_capitais()
    if not capitais_validas:
        logger.warning("Nenhuma capital encontrada em core.tb_capital.")
        return 0

    logger.info("Lendo casos de dengue de '%s'...", caminho_csv.name)
    df = pd.read_csv(caminho_csv, dtype={"cod_ibge_6": str, "ano_semana": str})

    registros = []
    ignoradas = 0

    for _, row in df.iterrows():
        cod_ibge = limpar_digitos(row["cod_ibge_6"])
        if cod_ibge not in capitais_validas:
            ignoradas += 1
            continue

        registros.append(
            (
                cod_ibge,
                limpar_digitos(row["ano_semana"]),
                para_int(row["ano"]),
                para_int(row["semana_epi"]),
                para_int(row["casos_dengue"]),
            )
        )

    if ignoradas:
        logger.warning("%d linhas ignoradas por código IBGE não cadastrado.", ignoradas)

    return loader.carregar_dengue_semanal(registros)


if __name__ == "__main__":
    configurar_logging()
    executar()
