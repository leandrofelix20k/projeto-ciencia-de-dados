-- ============================================================================
-- V4: Criação da tabela de indicadores socioeconômicos anuais
-- ============================================================================

CREATE TABLE IF NOT EXISTS dominio.tb_indicadores_socioeconomicos (
    codigo_ibge                CHAR(6)        NOT NULL REFERENCES core.tb_capital (codigo_ibge),
    ano                        SMALLINT       NOT NULL,
    alfabetizacao_pct          NUMERIC(5, 2),
    agua_canalizada_pct        NUMERIC(5, 2),
    acesso_rede_geral_agua_pct NUMERIC(5, 2),
    moradores_favelas_pct      NUMERIC(5, 2),
    renda_per_capita           NUMERIC(10, 2),

    PRIMARY KEY (codigo_ibge, ano)
);
