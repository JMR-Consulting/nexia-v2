-- ============================================================================================================
-- v0.43 · Migración 0035 · Planillas: liquidación completa y computable con variables (Pablo, 29/11; D-139)
-- La liquidación suma la indemnización vacacional (D. Leg. 713, art. 23) y la indemnización por despido arbitrario (D. S. 003-97-TR,
-- arts. 38 y 76; Ley MYPE, art. 56) y retiene sobre las vacaciones ONP o AFP y la renta de 5.ª con su cálculo definitivo al cese;
-- EsSalud del empleador sobre las vacaciones. Gratificaciones y CTS guardan el promedio de las remuneraciones variables regulares.
-- ============================================================================================================
ALTER TABLE pla_liquidacion
  ADD COLUMN vac_vencidas_dias integer NOT NULL DEFAULT 0 CHECK (vac_vencidas_dias BETWEEN 0 AND 90),
  ADD COLUMN indemnizacion_vacacional numeric(12,2) NOT NULL DEFAULT 0,
  ADD COLUMN despido boolean NOT NULL DEFAULT false,
  ADD COLUMN indemnizacion_despido numeric(12,2) NOT NULL DEFAULT 0,
  ADD COLUMN onp numeric(12,2) NOT NULL DEFAULT 0,
  ADD COLUMN afp numeric(12,2) NOT NULL DEFAULT 0,
  ADD COLUMN renta5 numeric(12,2) NOT NULL DEFAULT 0,
  ADD COLUMN essalud numeric(12,2) NOT NULL DEFAULT 0,
  ADD COLUMN neto numeric(12,2) NOT NULL DEFAULT 0,
  ADD CONSTRAINT pla_liquidacion_vencidas_check CHECK (vac_vencidas_dias <= vac_pendientes_dias);
ALTER TABLE pla_beneficio_linea ADD COLUMN variables numeric(12,2) NOT NULL DEFAULT 0;   -- promedio de horas extra regulares del semestre
ALTER TABLE pla_contrato DROP CONSTRAINT pla_contrato_salud_check,
  ADD CONSTRAINT pla_contrato_salud_check CHECK (salud IN ('essalud','sis','eps'));
ALTER TABLE pla_contrato DROP CONSTRAINT pla_contrato_sis_micro,
  ADD CONSTRAINT pla_contrato_sis_micro CHECK (salud <> 'sis' OR regimen = 'micro');   -- el SIS solo en la microempresa; la EPS en cualquiera
