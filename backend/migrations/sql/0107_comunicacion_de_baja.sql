-- 0107 · D-248: comunicación de baja de facturas y de sus notas electrónicas (VoidedDocuments de SUNAT).
-- R.S. 097-2012/SUNAT, art. 14 (mod. R.S. 114-2019/SUNAT): la factura y la nota vinculada no entregadas al adquirente se dan de
-- baja, aun con CDR de aceptación, a más tardar el sétimo día calendario desde el día siguiente al de la CDR.
-- 1. venta_baja: la comunicación (RA-AAAAMMDD-correlativo), su XML firmado, el ticket de sendSummary y la CDR de getStatus.
-- 2. venta_baja_linea: cada comprobante dado de baja con su motivo; al aceptarse, el documento de baja (BJV) que revierte la
--    venta por eventos (asiento espejo, reingreso al kárdex, cartera) y la venta queda anulada.
CREATE TABLE venta_baja (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  fecha_generacion date NOT NULL,
  correlativo integer NOT NULL CHECK (correlativo BETWEEN 1 AND 99999),
  fecha_referencia date NOT NULL CHECK (fecha_referencia <= fecha_generacion),   -- fecha de emisión de los comprobantes
  nombre text NOT NULL CHECK (nombre ~ '^[0-9]{11}-RA-[0-9]{8}-[0-9]{1,5}$'),        -- RUC-RA-AAAAMMDD-correlativo
  xml bytea NOT NULL,
  resumen text NOT NULL CHECK (length(resumen) BETWEEN 20 AND 100),
  estado text NOT NULL CHECK (estado IN ('firmado','enviado','aceptado','observado','rechazado','excepcion','error')),
  ticket text CHECK (ticket ~ '^[0-9A-Za-z-]{1,40}$'),
  codigo text CHECK (codigo ~ '^[0-9]{1,4}$'),
  descripcion text CHECK (length(descripcion) <= 500),
  observaciones text[] NOT NULL DEFAULT '{}',
  cdr bytea,
  aplicada boolean NOT NULL DEFAULT false,                                   -- las ventas ya quedaron anuladas en NEX.IA
  intentos integer NOT NULL DEFAULT 0 CHECK (intentos >= 0),
  generado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  generado_por uuid NOT NULL REFERENCES usuario(id),
  enviado_en timestamptz,
  consultado_en timestamptz,
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, fecha_generacion, correlativo),
  CHECK (estado <> 'enviado' OR ticket IS NOT NULL),
  CHECK (estado NOT IN ('aceptado','observado') OR cdr IS NOT NULL),
  CHECK (NOT aplicada OR estado IN ('aceptado','observado'))
);

CREATE TABLE venta_baja_linea (
  empresa_id uuid NOT NULL,
  baja_id uuid NOT NULL,
  linea smallint NOT NULL CHECK (linea BETWEEN 1 AND 500),
  venta_id uuid NOT NULL,
  motivo text NOT NULL CHECK (length(btrim(motivo)) BETWEEN 1 AND 100),
  documento_id uuid,                                                         -- documento BJV de la reversión, al aplicarse
  PRIMARY KEY (empresa_id, baja_id, linea),
  UNIQUE (empresa_id, baja_id, venta_id),
  UNIQUE (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, baja_id) REFERENCES venta_baja(empresa_id, id),
  FOREIGN KEY (empresa_id, venta_id) REFERENCES venta(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)
);
CREATE INDEX venta_baja_linea_venta ON venta_baja_linea (empresa_id, venta_id);

ALTER TABLE venta_baja ENABLE ROW LEVEL SECURITY;
ALTER TABLE venta_baja FORCE ROW LEVEL SECURITY;
ALTER TABLE venta_baja_linea ENABLE ROW LEVEL SECURITY;
ALTER TABLE venta_baja_linea FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON venta_baja USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE POLICY empresa ON venta_baja_linea USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON venta_baja FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('ventas');
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON venta_baja_linea FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('ventas');
GRANT SELECT, INSERT, UPDATE ON venta_baja, venta_baja_linea TO nexia_app;
GRANT SELECT ON venta_baja, venta_baja_linea TO nexia_motor;
COMMENT ON TABLE venta_baja IS 'capa=modulo;modulo=ventas';
COMMENT ON TABLE venta_baja_linea IS 'capa=modulo;modulo=ventas';
CREATE TRIGGER auditar_venta_baja AFTER INSERT OR UPDATE ON venta_baja FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_venta_baja_linea AFTER INSERT OR UPDATE ON venta_baja_linea FOR EACH ROW EXECUTE FUNCTION tg_auditar();
