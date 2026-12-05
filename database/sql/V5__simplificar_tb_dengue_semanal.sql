-- ============================================================================
-- V5: Simplifica dominio.tb_dengue_semanal
-- ============================================================================

ALTER TABLE dominio.tb_dengue_semanal
    DROP COLUMN IF EXISTS casos_confirmados,
    DROP COLUMN IF EXISTS casos_graves,
    DROP COLUMN IF EXISTS casos_hospitalizados,
    DROP COLUMN IF EXISTS obitos;
