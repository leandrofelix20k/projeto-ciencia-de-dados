"""Loader responsável pela carga de casos semanais de dengue em dominio.tb_dengue_semanal."""

import logging

from psycopg2.extras import execute_batch

from backend.utils.database import get_conexao_postgres

logger = logging.getLogger(__name__)


class LoaderDengue:
    """Gerencia o cache de capitais e o upsert em dominio.tb_dengue_semanal."""

    def carregar_codigos_capitais(self) -> set[str]:
        """Retorna o conjunto de codigo_ibge cadastrados em core.tb_capital."""
        conn = None
        cursor = None
        try:
            conn = get_conexao_postgres()
            cursor = conn.cursor()
            cursor.execute("SELECT codigo_ibge FROM core.tb_capital")
            return {row[0].strip() for row in cursor.fetchall()}
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def carregar_dengue_semanal(self, registros) -> int:
        """Executa upsert em lote em dominio.tb_dengue_semanal."""
        dados = list(registros)
        if not dados:
            logger.warning("Nenhum registro para carregar em dominio.tb_dengue_semanal.")
            return 0

        conn = None
        cursor = None
        try:
            conn = get_conexao_postgres()
            cursor = conn.cursor()

            sql_upsert = """
                INSERT INTO dominio.tb_dengue_semanal (
                    codigo_ibge, semana_epi, ano, semana, total_casos
                ) VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (codigo_ibge, semana_epi) DO UPDATE SET
                    ano = EXCLUDED.ano,
                    semana = EXCLUDED.semana,
                    total_casos = EXCLUDED.total_casos
            """

            logger.info(
                "Fazendo upsert de %d registros em dominio.tb_dengue_semanal...",
                len(dados),
            )
            execute_batch(cursor, sql_upsert, dados, page_size=1000)
            conn.commit()
            logger.info("Carga em dominio.tb_dengue_semanal concluída com sucesso.")
            return len(dados)
        except Exception as exc:
            if conn:
                conn.rollback()
            logger.error("Erro ao carregar dominio.tb_dengue_semanal: %s", exc)
            raise
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
