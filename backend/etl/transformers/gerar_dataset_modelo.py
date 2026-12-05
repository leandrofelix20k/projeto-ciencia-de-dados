"""Gera e atualiza a tabela consolidada dominio.tb_dataset_modelo a partir das tabelas-fonte."""

import logging

from backend.utils.database import get_conexao_postgres
from backend.utils.logger import configurar_logging

# Intervalo de anos consolidado na tabela do modelo (2026 permanece nas tabelas-fonte)
ANO_INICIO = 2022
ANO_FIM = 2025

logger = logging.getLogger(__name__)

SQL_CONSOLIDAR = """
WITH base AS (
    SELECT
        d.codigo_ibge,
        c.nome AS capital,
        c.uf,
        c.regiao,
        d.semana_epi,
        d.ano,
        LEAST(12, GREATEST(1, CEIL(d.semana * 12.0 / 52.0)))::smallint AS mes,
        d.semana,
        d.total_casos,
        p.populacao,
        ROUND((d.total_casos::numeric / p.populacao) * 100000, 2) AS incidencia_100k
    FROM dominio.tb_dengue_semanal d
    INNER JOIN core.tb_capital c
        ON c.codigo_ibge = d.codigo_ibge
    INNER JOIN dominio.tb_populacao_anual p
        ON p.codigo_ibge = d.codigo_ibge
       AND p.ano = d.ano
    WHERE d.ano BETWEEN %s AND %s
),
com_lags AS (
    SELECT
        b.*,
        cl.chuva_mm,
        cl.temp_media,
        cl.imputado_chuva,
        cl.imputado_temp,
        ind.alfabetizacao_pct,
        ind.agua_canalizada_pct,
        ind.acesso_rede_geral_agua_pct,
        ind.moradores_favelas_pct,
        ind.renda_per_capita,
        LAG(b.incidencia_100k, 1) OVER (
            PARTITION BY b.codigo_ibge ORDER BY b.ano, b.semana
        ) AS incidencia_lag_1sem,
        LAG(b.incidencia_100k, 2) OVER (
            PARTITION BY b.codigo_ibge ORDER BY b.ano, b.semana
        ) AS incidencia_lag_2sem,
        cl_ant.chuva_mm AS chuva_lag_1mes,
        cl_ant.temp_media AS temp_lag_1mes
    FROM base b
    LEFT JOIN dominio.tb_clima_mensal cl
        ON cl.codigo_ibge = b.codigo_ibge
       AND cl.ano = b.ano
       AND cl.mes = b.mes
    LEFT JOIN dominio.tb_clima_mensal cl_ant
        ON cl_ant.codigo_ibge = b.codigo_ibge
       AND cl_ant.ano = CASE WHEN b.mes = 1 THEN b.ano - 1 ELSE b.ano END
       AND cl_ant.mes = CASE WHEN b.mes = 1 THEN 12 ELSE b.mes - 1 END
    LEFT JOIN dominio.tb_indicadores_socioeconomicos ind
        ON ind.codigo_ibge = b.codigo_ibge
       AND ind.ano = 2022
)
INSERT INTO dominio.tb_dataset_modelo (
    codigo_ibge, capital, uf, regiao, semana_epi, ano, mes, semana,
    total_casos, populacao, incidencia_100k,
    chuva_mm, temp_media, imputado_chuva, imputado_temp,
    alfabetizacao_pct, agua_canalizada_pct, acesso_rede_geral_agua_pct,
    moradores_favelas_pct, renda_per_capita,
    incidencia_lag_1sem, incidencia_lag_2sem, chuva_lag_1mes, temp_lag_1mes
)
SELECT
    codigo_ibge, capital, uf, regiao, semana_epi, ano, mes, semana,
    total_casos, populacao, incidencia_100k,
    chuva_mm, temp_media, imputado_chuva, imputado_temp,
    alfabetizacao_pct, agua_canalizada_pct, acesso_rede_geral_agua_pct,
    moradores_favelas_pct, renda_per_capita,
    incidencia_lag_1sem, incidencia_lag_2sem, chuva_lag_1mes, temp_lag_1mes
FROM com_lags
ORDER BY capital, ano, semana
ON CONFLICT (codigo_ibge, semana_epi) DO UPDATE SET
    capital = EXCLUDED.capital,
    uf = EXCLUDED.uf,
    regiao = EXCLUDED.regiao,
    ano = EXCLUDED.ano,
    mes = EXCLUDED.mes,
    semana = EXCLUDED.semana,
    total_casos = EXCLUDED.total_casos,
    populacao = EXCLUDED.populacao,
    incidencia_100k = EXCLUDED.incidencia_100k,
    chuva_mm = EXCLUDED.chuva_mm,
    temp_media = EXCLUDED.temp_media,
    imputado_chuva = EXCLUDED.imputado_chuva,
    imputado_temp = EXCLUDED.imputado_temp,
    alfabetizacao_pct = EXCLUDED.alfabetizacao_pct,
    agua_canalizada_pct = EXCLUDED.agua_canalizada_pct,
    acesso_rede_geral_agua_pct = EXCLUDED.acesso_rede_geral_agua_pct,
    moradores_favelas_pct = EXCLUDED.moradores_favelas_pct,
    renda_per_capita = EXCLUDED.renda_per_capita,
    incidencia_lag_1sem = EXCLUDED.incidencia_lag_1sem,
    incidencia_lag_2sem = EXCLUDED.incidencia_lag_2sem,
    chuva_lag_1mes = EXCLUDED.chuva_lag_1mes,
    temp_lag_1mes = EXCLUDED.temp_lag_1mes;
"""


def executar(ano_inicio=ANO_INICIO, ano_fim=ANO_FIM):
    conn = None
    cursor = None
    try:
        conn = get_conexao_postgres()
        cursor = conn.cursor()

        logger.info(
            "Consolidando dominio.tb_dataset_modelo para o período %d–%d...",
            ano_inicio,
            ano_fim,
        )
        cursor.execute("TRUNCATE TABLE dominio.tb_dataset_modelo;")
        cursor.execute(SQL_CONSOLIDAR, (ano_inicio, ano_fim))
        total = cursor.rowcount
        conn.commit()
        logger.info("Consolidação concluída: %d registros atualizados.", total)
        return total
    except Exception as exc:
        if conn:
            conn.rollback()
        logger.error("Erro ao consolidar dominio.tb_dataset_modelo: %s", exc)
        raise
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


if __name__ == "__main__":
    configurar_logging()
    executar()
