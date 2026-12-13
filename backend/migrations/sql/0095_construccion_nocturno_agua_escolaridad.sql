-- ============================================================================================================
-- v1.03 · Migración 0095 · Construcción civil: turno nocturno, contacto con agua y asignación por escolaridad (Pablo, 13/12; D-221)
-- Tabla 22 de la PLAME: 0309 turno nocturno, 20 % del jornal básico por día; 0310 contacto directo con agua, 20 % del jornal
-- básico por día (tasa configurable); ambos remunerativos. 0211 asignación por escolaridad: 30 jornales básicos al año por hijo en
-- edad escolar, afecta solo a la renta de 5.ª. La empresa elige pagarla fraccionada cada mes (2.5 jornales por hijo en la semana que
-- cierra el mes, por defecto) o completa en la semana que cierra el mes que elija. El contrato del obrero lleva sus hijos con derecho.
-- ============================================================================================================
ALTER TABLE pla_cc_tasa
  ADD COLUMN nocturno numeric(6,4) NOT NULL DEFAULT 0.20 CHECK (nocturno >= 0 AND nocturno < 1),
  ADD COLUMN agua numeric(6,4) NOT NULL DEFAULT 0.20 CHECK (agua >= 0 AND agua < 1),
  ADD COLUMN escolaridad_jornales numeric(5,2) NOT NULL DEFAULT 30 CHECK (escolaridad_jornales >= 0),
  ADD COLUMN escolaridad_pago text NOT NULL DEFAULT 'mensual' CHECK (escolaridad_pago IN ('mensual','anual')),
  ADD COLUMN escolaridad_mes smallint NOT NULL DEFAULT 3 CHECK (escolaridad_mes BETWEEN 1 AND 12);   -- mes de pago si es anual
ALTER TABLE pla_cc_tareo
  ADD COLUMN dias_nocturno numeric(3,1) NOT NULL DEFAULT 0 CHECK (dias_nocturno >= 0),
  ADD COLUMN dias_agua numeric(3,1) NOT NULL DEFAULT 0 CHECK (dias_agua >= 0),
  ADD CONSTRAINT pla_cc_tareo_nocturno_agua CHECK (dias_nocturno <= dias AND dias_agua <= dias);
ALTER TABLE pla_contrato ADD COLUMN hijos_escolares smallint NOT NULL DEFAULT 0 CHECK (hijos_escolares BETWEEN 0 AND 20),
  ADD CONSTRAINT pla_contrato_escolaridad_construccion CHECK (hijos_escolares = 0 OR regimen = 'construccion');
ALTER TABLE pla_cc_linea
  ADD COLUMN nocturno numeric(12,2) NOT NULL DEFAULT 0, ADD COLUMN agua numeric(12,2) NOT NULL DEFAULT 0,
  ADD COLUMN escolaridad numeric(12,2) NOT NULL DEFAULT 0;
