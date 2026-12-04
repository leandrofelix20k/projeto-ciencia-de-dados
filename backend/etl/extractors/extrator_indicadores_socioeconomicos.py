"""Extrator de indicadores socioeconômicos das capitais a partir de arquivo CSV."""

import logging
from pathlib import Path

import pandas as pd

from backend.etl.loaders.loader_indicadores import LoaderIndicadores
from backend.utils.logger import configurar_logging
from backend.utils.sanitizer import normalizar_texto, para_float

# Parâmetros de execução
RAIZ_PROJETO = Path(__file__).resolve().parents[3]
ARQUIVO_CSV = RAIZ_PROJETO / "arquivos" / "IDHM 2022.csv"
ANO = 2022

logger = logging.getLogger(__name__)


def executar(caminho_csv=ARQUIVO_CSV, ano=ANO):
    caminho_csv = Path(caminho_csv)
    if not caminho_csv.exists():
        raise FileNotFoundError(f"Arquivo CSV não encontrado: {caminho_csv}")

    loader = LoaderIndicadores()
    mapa_capitais = loader.carregar_mapa_capitais_por_nome()
    if not mapa_capitais:
        logger.warning("Nenhuma capital encontrada em core.tb_capital.")
        return 0

    logger.info("Lendo indicadores socioeconômicos de '%s'...", caminho_csv.name)
    df = pd.read_csv(caminho_csv, decimal=",")

    registros = []
    sufixo = f"_{ano}"

    for _, row in df.iterrows():
        nome_capital = str(row["capital"]).strip()
        cod_ibge = mapa_capitais.get(normalizar_texto(nome_capital))
        if not cod_ibge:
            logger.warning("Capital não encontrada em core.tb_capital: '%s'", nome_capital)
            continue

        registros.append(
            (
                cod_ibge,
                ano,
                para_float(row.get(f"alfabetizacao{sufixo}", row.get("alfabetizacao"))),
                para_float(row.get(f"agua_canalizada{sufixo}", row.get("agua_canalizada"))),
                para_float(
                    row.get(
                        f"acesso_rede_geral_agua{sufixo}",
                        row.get("acesso_rede_geral_agua"),
                    )
                ),
                para_float(
                    row.get(
                        f"moradores_de_favelas{sufixo}",
                        row.get("moradores_de_favelas"),
                    )
                ),
                para_float(
                    row.get(f"renda_per_capita{sufixo}", row.get("renda_per_capita"))
                ),
            )
        )

    return loader.carregar_indicadores(registros)


if __name__ == "__main__":
    configurar_logging()
    executar()
