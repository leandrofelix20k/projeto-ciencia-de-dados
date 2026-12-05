-- ============================================================================
-- V6: Criação da tabela de clima mensal por capital
-- ============================================================================

CREATE TABLE IF NOT EXISTS dominio.tb_clima_mensal (
    codigo_ibge    CHAR(6)       NOT NULL REFERENCES core.tb_capital (codigo_ibge),
    ano            SMALLINT      NOT NULL,
    mes            SMALLINT      NOT NULL,
    chuva_mm       NUMERIC(8, 2) NOT NULL,
    temp_media     NUMERIC(5, 2) NOT NULL,
    imputado_chuva BOOLEAN       NOT NULL DEFAULT FALSE,
    imputado_temp  BOOLEAN       NOT NULL DEFAULT FALSE,

    PRIMARY KEY (codigo_ibge, ano, mes)
);
