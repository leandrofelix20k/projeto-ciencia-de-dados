"""Extrator de população anual das capitais brasileiras via API do IBGE."""

import logging

import requests

from backend.etl.loaders.loader_capital import LoaderCapital
from backend.utils.logger import configurar_logging

# Anos que deseja extrair da API do IBGE
ANOS = [2022, 2023, 2024, 2025, 2026]

URL_CENSO_2022 = (
    "https://servicodados.ibge.gov.br/api/v3/agregados/4714"
    "/periodos/2022/variaveis/93"
)
URL_ESTIMATIVAS = (
    "https://servicodados.ibge.gov.br/api/v3/agregados/6579"
    "/periodos/{periodos}/variaveis/9324"
)

logger = logging.getLogger(__name__)


def consultar_ibge(url, codigos_ibge_7):
    """Consulta a API do IBGE e devolve um dict {(cod_ibge_7, ano): populacao}."""
    resposta = requests.get(
        url,
        params={"localidades": f"N6[{','.join(codigos_ibge_7)}]"},
        timeout=30,
    )
    resposta.raise_for_status()

    resultado = {}
    for item in resposta.json():
        for bloco in item.get("resultados", []):
            for serie in bloco.get("series", []):
                cod7 = serie["localidade"]["id"]
                for ano, valor in serie.get("serie", {}).items():
                    if ano.isdigit() and str(valor).isdigit():
                        resultado[(cod7, int(ano))] = int(valor)
    return resultado


def executar(anos=ANOS):
    loader = LoaderCapital()
    capitais = loader.carregar_capitais()
    codigos_7 = [cod7 for _, cod7 in capitais]

    populacao_por_capital = {}

    if 2022 in anos:
        logger.info("Buscando Censo 2022 no IBGE...")
        populacao_por_capital.update(consultar_ibge(URL_CENSO_2022, codigos_7))

    anos_estimativa = [ano for ano in anos if ano != 2022]
    if anos_estimativa:
        periodos = "|".join(str(ano) for ano in anos_estimativa)
        url = URL_ESTIMATIVAS.format(periodos=periodos)
        logger.info("Buscando Estimativas (%s) no IBGE...", periodos)
        populacao_por_capital.update(consultar_ibge(url, codigos_7))

    registros = []
    for cod6, cod7 in capitais:
        for ano in anos:
            pop = populacao_por_capital.get((cod7, ano))
            # IBGE não publicou estimativa em 2023 (ano de divulgação do Censo 2022):
            # interpola linearmente entre 2022 e 2024 quando disponíveis.
            if pop is None and ano == 2023:
                pop_2022 = populacao_por_capital.get((cod7, 2022))
                pop_2024 = populacao_por_capital.get((cod7, 2024))
                if pop_2022 is not None and pop_2024 is not None:
                    pop = round((pop_2022 + pop_2024) / 2)
            if pop is not None:
                registros.append((cod6, ano, pop))

    loader.carregar_populacao_anual(registros)


if __name__ == "__main__":
    configurar_logging()
    executar()
