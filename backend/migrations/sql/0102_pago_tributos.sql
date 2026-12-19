-- ============================================================================================================
-- v1.10 · Migración 0102 · Tesorería: pago de tributos (D-232)
-- Hallado al armar la empresa de demostración: Tesorería no tenía cómo registrar el pago del PDT 621 (IGV y pago a cuenta de la renta),
-- de la PLAME (EsSalud, ONP, renta de quinta) ni de las retenciones de cuarta. El pago sale de la cuenta del banco como un movimiento
-- (concepto «tributo», documento TRI) y su asiento lo da la plantilla tesoreria.pago_tributo, configurable (D-213): cargo a la cuenta
-- del tributo por pagar de cada concepto y abono al banco. El detalle del formulario queda en tes_tributo.
-- ============================================================================================================
ALTER TABLE tes_movimiento DROP CONSTRAINT tes_movimiento_concepto_check;
ALTER TABLE tes_movimiento ADD CONSTRAINT tes_movimiento_concepto_check
  CHECK (concepto IN ('cancelacion','detraccion','comision','itf','interes','tributo'));
ALTER TABLE tes_movimiento ADD CONSTRAINT tes_movimiento_tributo CHECK (concepto <> 'tributo' OR tipo = 'pago');

CREATE TABLE tes_tributo (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,                                              -- el movimiento del banco (documento TRI)
  formulario text NOT NULL CHECK (formulario IN ('621','601','1662')),      -- PDT 621, PLAME (601) o boleta de pago 1662
  periodo text NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),     -- periodo tributario que se paga
  numero_orden text CHECK (numero_orden ~ '^[0-9]{6,15}$'),                 -- número de orden de la constancia de SUNAT
  conceptos jsonb NOT NULL CHECK (jsonb_typeof(conceptos) = 'object' AND conceptos <> '{}'),   -- {"igv": "1850.00", "renta_tercera": "420.00"}
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES tes_movimiento (empresa_id, documento_id)
);
CREATE INDEX tes_tributo_periodo ON tes_tributo (empresa_id, periodo);
ALTER TABLE tes_tributo ENABLE ROW LEVEL SECURITY;
ALTER TABLE tes_tributo FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON tes_tributo USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON tes_tributo FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('tesoreria');
CREATE TRIGGER auditar_tes_tributo AFTER INSERT OR UPDATE OR DELETE ON tes_tributo FOR EACH ROW EXECUTE FUNCTION tg_auditar();
COMMENT ON TABLE tes_tributo IS 'capa=modulo;modulo=tesoreria';
GRANT SELECT, INSERT ON tes_tributo TO nexia_app;
