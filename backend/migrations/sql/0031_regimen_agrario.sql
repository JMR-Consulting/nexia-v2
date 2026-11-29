-- ============================================================================================================
-- v0.39 · Migración 0031 · Planillas: régimen laboral agrario (Ley 31110; Pablo, 29/11; D-134)
-- Contrato agrario del personal operativo (no el administrativo ni el de soporte técnico), con remuneración básica no menor a la
-- RMV. Por omisión la gratificación (16.66 %) y la CTS (9.72 %) se pagan prorrateadas cada mes; el trabajador puede elegir
-- recibirlas en sus oportunidades. BETA del 30 % de la RMV, no remunerativa. EsSalud agrario por vigencia; la empresa grande
-- (100 o más trabajadores o ventas sobre 1,700 UIT) aporta la tasa general.
-- ============================================================================================================
ALTER TABLE pla_contrato DROP CONSTRAINT pla_contrato_regimen_check,
  ADD CONSTRAINT pla_contrato_regimen_check CHECK (regimen IN ('general','pequena','micro','construccion','agrario')),
  ADD COLUMN area text NOT NULL DEFAULT 'operativa' CHECK (area IN ('operativa','administrativa','soporte')),
  ADD COLUMN prorratea boolean NOT NULL DEFAULT true,
  ADD CONSTRAINT pla_contrato_agrario_coherente CHECK (regimen <> 'agrario' OR (area = 'operativa' AND pago = 'mensual'));
ALTER TABLE pla_parametro ADD COLUMN essalud_agrario numeric(6,4) NOT NULL DEFAULT 0.0700 CHECK (essalud_agrario > 0 AND essalud_agrario < 1);
ALTER TABLE pla_perfil ADD COLUMN agraria_grande boolean NOT NULL DEFAULT false;
ALTER TABLE pla_planilla_linea ADD COLUMN beta numeric(12,2) NOT NULL DEFAULT 0, ADD COLUMN grati_pagada numeric(12,2) NOT NULL DEFAULT 0,
  ADD COLUMN cts_pagada numeric(12,2) NOT NULL DEFAULT 0;
