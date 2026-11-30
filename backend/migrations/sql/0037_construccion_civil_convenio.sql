-- ============================================================================================================
-- v0.45 · Migración 0037 · Construcción civil según el convenio CAPECO-FTCCP 2026 (Pablo, 29/11; D-141)
-- Bonificación extraordinaria de la Ley 30334 sobre la gratificación provisionada y renta de 5.ª en la planilla semanal: se calcula
-- por mes (Reglamento de la LIR, art. 40) y se retiene en las semanas que se pagan en ese mes.
-- ============================================================================================================
ALTER TABLE pla_cc_linea ADD COLUMN bonificacion numeric(12,2) NOT NULL DEFAULT 0,
  ADD COLUMN renta5 numeric(12,2) NOT NULL DEFAULT 0;
