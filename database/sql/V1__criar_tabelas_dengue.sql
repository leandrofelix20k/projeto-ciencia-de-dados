-- ============================================================================
-- V1 : Criação das tabelas iniciais de domínio para análise de Dengue
-- ============================================================================

-- 1. Dimensão de Capitais Brasileiras (chave de junção entre Dengue, Clima e IDHM)
CREATE TABLE IF NOT EXISTS dominio.tb_dim_capital (
    codigo_ibge     CHAR(6)      PRIMARY KEY,          -- Código IBGE 6 dígitos (padrão SINAN)
    codigo_ibge_7   CHAR(7)      NOT NULL UNIQUE,      -- Código IBGE 7 dígitos (padrão IBGE/Atlas Brasil)
    nome            VARCHAR(100) NOT NULL,
    uf              CHAR(2)      NOT NULL,
    regiao          VARCHAR(20)  NOT NULL,
    populacao       INTEGER,                           -- Preenchido via dataset IBGE (para taxa de incidência)
    idhm            NUMERIC(5, 3)                      -- Preenchido via dataset Atlas Brasil / PNUD
);

-- 2. Fato de casos semanais de Dengue por capital (alimentada pelo ETL do SINAN)
CREATE TABLE IF NOT EXISTS dominio.tb_fato_dengue_semanal (
    codigo_ibge          CHAR(6)  NOT NULL REFERENCES dominio.tb_dim_capital (codigo_ibge),
    semana_epi           CHAR(6)  NOT NULL,          -- Formato YYYYWW (ex.: '202501')
    ano                  SMALLINT NOT NULL,
    semana               SMALLINT NOT NULL,
    total_casos          INTEGER  NOT NULL DEFAULT 0,
    casos_confirmados    INTEGER  NOT NULL DEFAULT 0,
    casos_graves         INTEGER  NOT NULL DEFAULT 0,
    casos_hospitalizados INTEGER  NOT NULL DEFAULT 0,
    obitos               INTEGER  NOT NULL DEFAULT 0,

    PRIMARY KEY (codigo_ibge, semana_epi)
);

CREATE INDEX IF NOT EXISTS idx_tb_fato_dengue_ano_semana
    ON dominio.tb_fato_dengue_semanal (ano, semana);
