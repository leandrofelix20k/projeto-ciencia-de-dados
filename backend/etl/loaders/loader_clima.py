"""Loader responsável pela carga de dados climáticos em dominio.tb_clima_mensal."""

import logging

from psycopg2.extras import execute_batch

from backend.utils.database import get_conexao_postgres
from backend.utils.sanitizer import normalizar_texto

logger = logging.getLogger(__name__)


class LoaderClima:
    """Gerencia o cache de capitais por nome e o upsert em dominio.tb_clima_mensal."""

    def carregar_mapa_capitais_por_nome(self) -> dict[str, str]:
        """Retorna {nome_normalizado: codigo_ibge} de core.tb_capital."""
        conn = None
        cursor = None
        try:
            conn = get_conexao_postgres()
            cursor = conn.cursor()
            cursor.execute("SELECT nome, codigo_ibge FROM core.tb_capital")
            return {
                normalizar_texto(nome): codigo_ibge.strip()
                for nome, codigo_ibge in cursor.fetchall()
            }
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def carregar_clima_mensal(self, registros) -> int:
        """Executa upsert em lote em dominio.tb_clima_mensal."""
        dados = list(registros)
        if not dados:
            logger.warning("Nenhum registro para carregar em dominio.tb_clima_mensal.")
            return 0

        conn = None
        cursor = None
        try:
            conn = get_conexao_postgres()
            cursor = conn.cursor()

            sql_upsert = """
                INSERT INTO dominio.tb_clima_mensal (
                    codigo_ibge, ano, mes, chuva_mm, temp_media,
                    imputado_chuva, imputado_temp
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (codigo_ibge, ano, mes) DO UPDATE SET
                    chuva_mm = EXCLUDED.chuva_mm,
                    temp_media = EXCLUDED.temp_media,
                    imputado_chuva = EXCLUDED.imputado_chuva,
                    imputado_temp = EXCLUDED.imputado_temp
            """

            logger.info(
                "Fazendo upsert de %d registros em dominio.tb_clima_mensal...",
                len(dados),
            )
            execute_batch(cursor, sql_upsert, dados, page_size=500)
            conn.commit()
            logger.info("Carga em dominio.tb_clima_mensal concluída com sucesso.")
            return len(dados)
        except Exception as exc:
            if conn:
                conn.rollback()
            logger.error("Erro ao carregar dominio.tb_clima_mensal: %s", exc)
            raise
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
