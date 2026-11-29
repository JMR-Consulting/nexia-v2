-- ============================================================================================================
-- v0.34 · Migración 0026 · Planillas: SIS de la microempresa y ajustes de P-71 (Pablo, 29/11; D-129)
-- La microempresa aporta EsSalud 9 % o, si cumple las condiciones del SIS semicontributivo, el aporte fijo del empleador
-- (S/ 15 mensuales por trabajador; editable con vigencia). El SIS solo vale para contratos de microempresa.
-- ============================================================================================================
ALTER TABLE pla_parametro ADD COLUMN sis numeric(10,2) NOT NULL DEFAULT 15.00 CHECK (sis > 0);
ALTER TABLE pla_contrato ADD COLUMN salud text NOT NULL DEFAULT 'essalud' CHECK (salud IN ('essalud','sis')),
                         ADD CONSTRAINT pla_contrato_sis_micro CHECK (salud = 'essalud' OR regimen = 'micro');
ALTER TABLE pla_planilla_linea ADD COLUMN sis numeric(12,2) NOT NULL DEFAULT 0;
