-- ============================================================================
-- V7: Criação da tabela consolidada para alimentação do modelo de ML
-- ============================================================================

CREATE TABLE IF NOT EXISTS dominio.tb_dataset_modelo (
    codigo_ibge                CHAR(6)        NOT NULL REFERENCES core.tb_capital (codigo_ibge),
    capital                    VARCHAR(100)   NOT NULL,
    uf                         CHAR(2)        NOT NULL,
    regiao                     VARCHAR(20)    NOT NULL,
    semana_epi                 CHAR(6)        NOT NULL,
    ano                        SMALLINT       NOT NULL,
    mes                        SMALLINT       NOT NULL,
    semana                     SMALLINT       NOT NULL,
    total_casos                INTEGER        NOT NULL,
    populacao                  INTEGER        NOT NULL,
    incidencia_100k            NUMERIC(10, 2) NOT NULL,
    chuva_mm                   NUMERIC(8, 2),
    temp_media                 NUMERIC(5, 2),
    imputado_chuva             BOOLEAN,
    imputado_temp              BOOLEAN,
    alfabetizacao_pct          NUMERIC(5, 2),
    agua_canalizada_pct        NUMERIC(5, 2),
    acesso_rede_geral_agua_pct NUMERIC(5, 2),
    moradores_favelas_pct      NUMERIC(5, 2),
    renda_per_capita           NUMERIC(10, 2),
    incidencia_lag_1sem        NUMERIC(10, 2),
    incidencia_lag_2sem        NUMERIC(10, 2),
    chuva_lag_1mes             NUMERIC(8, 2),
    temp_lag_1mes              NUMERIC(5, 2),

    PRIMARY KEY (codigo_ibge, semana_epi)
);

CREATE INDEX IF NOT EXISTS idx_tb_dataset_modelo_ano_semana
    ON dominio.tb_dataset_modelo (ano, semana);
