-- ============================================================================
-- V3: Criação da tabela de população anual das capitais
-- ============================================================================

CREATE TABLE IF NOT EXISTS dominio.tb_populacao_anual (
    codigo_ibge CHAR(6)  NOT NULL REFERENCES core.tb_capital (codigo_ibge),
    ano         SMALLINT NOT NULL,
    populacao   INTEGER  NOT NULL,

    PRIMARY KEY (codigo_ibge, ano)
);
