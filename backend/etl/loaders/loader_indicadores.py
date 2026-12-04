"""Loader responsável por carregar indicadores socioeconômicos em dominio.tb_indicadores_socioeconomicos."""

import logging
from typing import Dict, Iterable, Tuple

from psycopg2.extras import execute_batch

from backend.utils.database import get_conexao_postgres
from backend.utils.sanitizer import normalizar_texto

logger = logging.getLogger(__name__)


class LoaderIndicadores:
    """Gerencia o cache de capitais por nome e o upsert de indicadores socioeconômicos."""

    def carregar_mapa_capitais_por_nome(self) -> Dict[str, str]:
        """Retorna dicionário {nome_normalizado: codigo_ibge} de core.tb_capital."""
        conn = None
        cursor = None
        try:
            conn = get_conexao_postgres()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT nome, codigo_ibge
                FROM core.tb_capital
                """
            )
            return {
                normalizar_texto(nome): codigo_ibge.strip()
                for nome, codigo_ibge in cursor.fetchall()
            }
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def carregar_indicadores(
        self,
        registros: Iterable[
            Tuple[str, int, float | None, float | None, float | None, float | None, float | None]
        ],
    ) -> int:
        """
        Executa upsert em lote na tabela dominio.tb_indicadores_socioeconomicos.

        Args:
            registros: Iterável de tuplas (codigo_ibge, ano, alfabetizacao_pct,
                agua_canalizada_pct, acesso_rede_geral_agua_pct,
                moradores_favelas_pct, renda_per_capita).

        Returns:
            Quantidade de registros enviados para upsert.
        """
        dados = list(registros)
        if not dados:
            logger.warning(
                "Nenhum registro para carregar em dominio.tb_indicadores_socioeconomicos."
            )
            return 0

        conn = None
        cursor = None
        try:
            conn = get_conexao_postgres()
            cursor = conn.cursor()

            sql_upsert = """
                INSERT INTO dominio.tb_indicadores_socioeconomicos (
                    codigo_ibge,
                    ano,
                    alfabetizacao_pct,
                    agua_canalizada_pct,
                    acesso_rede_geral_agua_pct,
                    moradores_favelas_pct,
                    renda_per_capita
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (codigo_ibge, ano) DO UPDATE SET
                    alfabetizacao_pct = EXCLUDED.alfabetizacao_pct,
                    agua_canalizada_pct = EXCLUDED.agua_canalizada_pct,
                    acesso_rede_geral_agua_pct = EXCLUDED.acesso_rede_geral_agua_pct,
                    moradores_favelas_pct = EXCLUDED.moradores_favelas_pct,
                    renda_per_capita = EXCLUDED.renda_per_capita
            """

            logger.info(
                "Fazendo upsert de %d registros em dominio.tb_indicadores_socioeconomicos...",
                len(dados),
            )
            execute_batch(cursor, sql_upsert, dados)
            conn.commit()
            logger.info(
                "Carga em dominio.tb_indicadores_socioeconomicos concluída com sucesso."
            )
            return len(dados)
        except Exception as exc:
            if conn:
                conn.rollback()
            logger.error(
                "Erro ao carregar dominio.tb_indicadores_socioeconomicos: %s", exc
            )
            raise
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
