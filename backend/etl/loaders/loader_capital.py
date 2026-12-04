"""Loader responsável pela leitura de capitais e carga de população anual no PostgreSQL."""

import logging
from typing import Iterable, Tuple

from psycopg2.extras import execute_batch

from backend.utils.database import get_conexao_postgres

logger = logging.getLogger(__name__)


class LoaderCapital:
    """Gerencia consultas em core.tb_capital e carga em dominio.tb_populacao_anual."""

    def carregar_capitais(self) -> list[tuple[str, str]]:
        """Retorna lista de (codigo_ibge, codigo_ibge_7) cadastrados no banco."""
        conn = None
        cursor = None
        try:
            conn = get_conexao_postgres()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT codigo_ibge, codigo_ibge_7
                FROM core.tb_capital
                ORDER BY codigo_ibge
                """
            )
            return [(c6.strip(), c7.strip()) for c6, c7 in cursor.fetchall()]
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def carregar_populacao_anual(
        self, registros: Iterable[Tuple[str, int, int]]
    ) -> int:
        """
        Executa upsert em lote na tabela dominio.tb_populacao_anual.

        Args:
            registros: Iterável de tuplas (codigo_ibge, ano, populacao).

        Returns:
            Quantidade de registros enviados para upsert.
        """
        dados = list(registros)
        if not dados:
            logger.warning("Nenhum registro para carregar em dominio.tb_populacao_anual.")
            return 0

        conn = None
        cursor = None
        try:
            conn = get_conexao_postgres()
            cursor = conn.cursor()

            sql_upsert = """
                INSERT INTO dominio.tb_populacao_anual (codigo_ibge, ano, populacao)
                VALUES (%s, %s, %s)
                ON CONFLICT (codigo_ibge, ano) DO UPDATE SET
                    populacao = EXCLUDED.populacao
            """

            logger.info(
                "Fazendo upsert de %d registros em dominio.tb_populacao_anual...",
                len(dados),
            )
            execute_batch(cursor, sql_upsert, dados)
            conn.commit()
            logger.info("Carga em dominio.tb_populacao_anual concluída com sucesso.")
            return len(dados)
        except Exception as exc:
            if conn:
                conn.rollback()
            logger.error("Erro ao carregar dominio.tb_populacao_anual: %s", exc)
            raise
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
