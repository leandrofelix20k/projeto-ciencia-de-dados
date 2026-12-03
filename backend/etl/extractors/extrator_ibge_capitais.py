"""
Extrator de População e IDHM das capitais brasileiras via API oficial do IBGE.

Fontes:
- População estimada: API de Agregados IBGE (Agregado 6579, variável 9324, último período).
- IDHM municipal: API de Pesquisas IBGE (Pesquisa 10111, indicador 329756 - PNUD/Atlas Brasil).
"""

import logging
from typing import Dict

import requests

from backend.etl.loaders.loader_capital import LoaderCapital

logger = logging.getLogger(__name__)

URL_POPULACAO_IBGE = (
    "https://servicodados.ibge.gov.br/api/v3/agregados/6579"
    "/periodos/-1/variaveis/9324"
)
URL_IDHM_IBGE = "https://servicodados.ibge.gov.br/api/v1/pesquisas/10111/resultados"


class ExtratorIBGECapitais:
    """Extrai população e IDHM das capitais na API do IBGE e atualiza o PostgreSQL."""

    def __init__(self, timeout: int = 30) -> None:
        self.timeout = timeout
        self.loader = LoaderCapital()

    def extrair_populacao(self, codigos_ibge_7: list[str]) -> Dict[str, int]:
        """Consulta a população estimada mais recente por código IBGE de 7 dígitos."""
        localidades = f"N6[{','.join(codigos_ibge_7)}]"
        logger.info(
            "Consultando população estimada na API do IBGE para %d capitais...",
            len(codigos_ibge_7),
        )
        resposta = requests.get(
            URL_POPULACAO_IBGE,
            params={"localidades": localidades},
            timeout=self.timeout,
        )
        resposta.raise_for_status()
        payload = resposta.json()

        populacao_por_ibge7: Dict[str, int] = {}
        for item in payload:
            for resultado in item.get("resultados", []):
                for serie_item in resultado.get("series", []):
                    cod7 = str(serie_item["localidade"]["id"]).strip()
                    serie = serie_item.get("serie", {})
                    # Pega o período mais recente com valor numérico válido
                    for periodo in sorted(serie.keys(), reverse=True):
                        valor = serie[periodo]
                        if valor and str(valor).isdigit():
                            populacao_por_ibge7[cod7] = int(valor)
                            break

        logger.info("População obtida para %d capitais.", len(populacao_por_ibge7))
        return populacao_por_ibge7

    def extrair_idhm(self, codigos_ibge_6: list[str]) -> Dict[str, float]:
        """Consulta o IDHM municipal mais recente por código IBGE de 6 dígitos."""
        url = f"{URL_IDHM_IBGE}/{'|'.join(codigos_ibge_6)}"
        logger.info(
            "Consultando IDHM municipal na API do IBGE para %d capitais...",
            len(codigos_ibge_6),
        )
        resposta = requests.get(url, timeout=self.timeout)
        resposta.raise_for_status()
        payload = resposta.json()

        idhm_por_ibge6: Dict[str, float] = {}
        for indicador in payload:
            for item in indicador.get("res", []):
                cod6 = str(item.get("localidade", "")).strip()
                anos = item.get("res", {})
                for ano in sorted(anos.keys(), reverse=True):
                    valor = anos[ano]
                    if valor is not None and str(valor).strip() not in ("", "-", "..."):
                        try:
                            idhm_por_ibge6[cod6] = round(float(valor), 3)
                            break
                        except ValueError:
                            continue

        logger.info("IDHM obtido para %d capitais.", len(idhm_por_ibge6))
        return idhm_por_ibge6

    def executar(self) -> int:
        """Executa a extração na API do IBGE e carrega os dados em dominio.tb_dim_capital."""
        capitais = self.loader.carregar_capitais()
        if not capitais:
            logger.warning(
                "Nenhuma capital encontrada em dominio.tb_dim_capital. "
                "Verifique se as migrações V1 e V2 do Flyway foram aplicadas."
            )
            return 0

        codigos_6 = [c6 for c6, _ in capitais]
        codigos_7 = [c7 for _, c7 in capitais]

        populacao_map = self.extrair_populacao(codigos_7)
        idhm_map = self.extrair_idhm(codigos_6)

        registros_atualizacao = []
        faltantes = 0
        for cod6, cod7 in capitais:
            pop = populacao_map.get(cod7)
            idhm = idhm_map.get(cod6)
            if pop is None or idhm is None:
                logger.warning(
                    "Dados incompletos para capital %s (IBGE7=%s): populacao=%s, idhm=%s",
                    cod6,
                    cod7,
                    pop,
                    idhm,
                )
                faltantes += 1
            registros_atualizacao.append((pop, idhm, cod6))

        if faltantes:
            logger.warning("%d capitais ficaram com população ou IDHM ausente.", faltantes)

        return self.loader.atualizar_populacao_idhm(registros_atualizacao)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    extrator = ExtratorIBGECapitais()
    extrator.executar()
