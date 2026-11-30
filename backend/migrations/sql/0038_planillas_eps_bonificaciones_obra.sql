-- ============================================================================================================
-- v0.46 · Migración 0038 · Planillas: crédito EPS y bonificaciones de obra (Pablo, 29/11; D-142)
-- Crédito EPS: 25 % del aporte a EsSalud del afiliado, con tope de 10 % de la UIT, que se paga a la EPS (Ley 26790, art. 15).
-- Construcción civil (tabla CAPECO-FTCCP 2026): bonificación por altura 8 % del jornal en los días con riesgo de caída libre,
-- bonificación por alta especialización (BAE) por especialidad del operario, asfalto caliente S/ 4.50 por día y jornal de los feriados
-- no laborados. Tasas editables por vigencia.
-- ============================================================================================================
ALTER TABLE pla_planilla_linea ADD COLUMN credito_eps numeric(12,2) NOT NULL DEFAULT 0;
ALTER TABLE pla_cc_tasa
  ADD COLUMN altura numeric(6,4) NOT NULL DEFAULT 0.08 CHECK (altura >= 0 AND altura < 1),
  ADD COLUMN asfalto numeric(8,2) NOT NULL DEFAULT 4.50 CHECK (asfalto >= 0),
  ADD COLUMN bae_equipo_mediano numeric(6,4) NOT NULL DEFAULT 0.08 CHECK (bae_equipo_mediano >= 0 AND bae_equipo_mediano < 1),
  ADD COLUMN bae_equipo_pesado numeric(6,4) NOT NULL DEFAULT 0.10 CHECK (bae_equipo_pesado >= 0 AND bae_equipo_pesado < 1),
  ADD COLUMN bae_electromecanico numeric(6,4) NOT NULL DEFAULT 0.22 CHECK (bae_electromecanico >= 0 AND bae_electromecanico < 1),
  ADD COLUMN bae_soldador_6g numeric(6,4) NOT NULL DEFAULT 0.25 CHECK (bae_soldador_6g >= 0 AND bae_soldador_6g < 1),
  ADD COLUMN bae_topografo numeric(6,4) NOT NULL DEFAULT 0.09 CHECK (bae_topografo >= 0 AND bae_topografo < 1);
ALTER TABLE pla_contrato ADD COLUMN especialidad text
  CHECK (especialidad IN ('equipo_mediano','equipo_pesado','electromecanico','soldador_6g','topografo')),
  ADD CONSTRAINT pla_contrato_especialidad_operario CHECK (especialidad IS NULL OR categoria = 'operario');
ALTER TABLE pla_cc_tareo
  ADD COLUMN dias_altura numeric(3,1) NOT NULL DEFAULT 0 CHECK (dias_altura >= 0),
  ADD COLUMN dias_asfalto numeric(3,1) NOT NULL DEFAULT 0 CHECK (dias_asfalto >= 0),
  ADD COLUMN feriados numeric(3,1) NOT NULL DEFAULT 0 CHECK (feriados >= 0 AND feriados <= 2),
  ADD CONSTRAINT pla_cc_tareo_dias_bonificados CHECK (dias_altura <= dias AND dias_asfalto <= dias);
ALTER TABLE pla_cc_linea
  ADD COLUMN altura numeric(12,2) NOT NULL DEFAULT 0, ADD COLUMN bae numeric(12,2) NOT NULL DEFAULT 0,
  ADD COLUMN feriados numeric(12,2) NOT NULL DEFAULT 0, ADD COLUMN asfalto numeric(12,2) NOT NULL DEFAULT 0;
