"""Loader responsável por atualizar população e IDHM em dominio.tb_dim_capital."""

import logging
from typing import Iterable, Tuple

from psycopg2.extras import execute_batch

from backend.utils.database import get_conexao_postgres

logger = logging.getLogger(__name__)


class LoaderCapital:
    """Carrega atributos demográficos (população e IDHM) em dominio.tb_dim_capital."""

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
                FROM dominio.tb_dim_capital
                ORDER BY codigo_ibge
                """
            )
            return [(c6.strip(), c7.strip()) for c6, c7 in cursor.fetchall()]
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def atualizar_populacao_idhm(
        self, registros: Iterable[Tuple[int | None, float | None, str]]
    ) -> int:
        """
        Atualiza populacao e idhm em lote na tabela dominio.tb_dim_capital.

        Args:
            registros: Iterável de tuplas (populacao, idhm, codigo_ibge).

        Returns:
            Quantidade de registros enviados para atualização.
        """
        dados = list(registros)
        if not dados:
            logger.warning("Nenhum registro para atualizar em dominio.tb_dim_capital.")
            return 0

        conn = None
        cursor = None
        try:
            conn = get_conexao_postgres()
            cursor = conn.cursor()

            sql_update = """
                UPDATE dominio.tb_dim_capital
                SET populacao = %s,
                    idhm = %s
                WHERE codigo_ibge = %s
            """

            logger.info(
                "Atualizando população e IDHM de %d capitais em dominio.tb_dim_capital...",
                len(dados),
            )
            execute_batch(cursor, sql_update, dados)
            conn.commit()
            logger.info("Atualização de dominio.tb_dim_capital concluída com sucesso.")
            return len(dados)
        except Exception as exc:
            if conn:
                conn.rollback()
            logger.error("Erro ao atualizar dominio.tb_dim_capital: %s", exc)
            raise
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
