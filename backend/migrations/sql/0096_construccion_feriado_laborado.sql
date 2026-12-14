-- ============================================================================================================
-- v1.04 · Migración 0096 · Construcción civil: feriado laborado (cierra P-75 (3); D-222)
-- Convenio CAPECO-FTCCP: si el obrero labora el feriado, se paga el descanso (un jornal), el trabajo realizado (en el básico) y una
-- sobretasa del 100 % del jornal, más el 10 % de la BUC y el 25 % de la BAE de su ocupación por ese día. Tasas configurables por vigencia.
-- Tabla 22 de la PLAME: el descanso va a 0115 con los feriados; la sobretasa y los adicionales a 0107 (trabajo en día feriado).
-- ============================================================================================================
ALTER TABLE pla_cc_tasa
  ADD COLUMN feriado_sobretasa numeric(6,4) NOT NULL DEFAULT 1.00 CHECK (feriado_sobretasa >= 0 AND feriado_sobretasa <= 3),
  ADD COLUMN feriado_buc numeric(6,4) NOT NULL DEFAULT 0.10 CHECK (feriado_buc >= 0 AND feriado_buc < 1),
  ADD COLUMN feriado_bae numeric(6,4) NOT NULL DEFAULT 0.25 CHECK (feriado_bae >= 0 AND feriado_bae < 1);
ALTER TABLE pla_cc_tareo
  ADD COLUMN feriados_laborados numeric(3,1) NOT NULL DEFAULT 0 CHECK (feriados_laborados >= 0),
  ADD CONSTRAINT pla_cc_tareo_feriados_laborados CHECK (feriados_laborados <= dias);
ALTER TABLE pla_cc_linea ADD COLUMN feriado_laborado numeric(12,2) NOT NULL DEFAULT 0;
