-- ============================================================================================================
-- v0.44 · Migración 0036 · Planillas: vacaciones gozadas (Pablo, 29/11; D-140)
-- Los días de descanso vacacional del mes son novedad de la planilla; su remuneración vacacional se carga a la provisión 411501 en
-- lugar del gasto del mes, que ya se reconoció mes a mes en la provisión.
-- ============================================================================================================
ALTER TABLE pla_novedad ADD COLUMN vacaciones integer NOT NULL DEFAULT 0 CHECK (vacaciones BETWEEN 0 AND 30);
ALTER TABLE pla_planilla_linea ADD COLUMN vacaciones_gozadas numeric(12,2) NOT NULL DEFAULT 0;
