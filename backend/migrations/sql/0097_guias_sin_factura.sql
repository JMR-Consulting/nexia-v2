-- ============================================================================================================
-- v1.05 · Migración 0097 · Contabilidad: control de guías de remisión sin factura (P-84; D-223)
-- Registro de las guías de remisión del remitente que emitió la empresa (a mano o pegadas desde la lista de SUNAT o de su sistema
-- de emisión) con su motivo de traslado según el catálogo 20 de SUNAT. Las guías de venta (01 venta, 03 venta con entrega a
-- terceros, 09 exportación, 14 venta sujeta a confirmación, 18 emisor itinerante) deben ampararse en un comprobante de venta: el
-- control las cruza con las guías del remitente adjuntas al expediente de los comprobantes de venta (D-146) y alerta las que no
-- tienen factura ni boleta. Los demás motivos no exigen comprobante de venta.
-- ============================================================================================================
CREATE TABLE ctb_guia (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  guia text NOT NULL CHECK (guia ~ '^[A-Z0-9]{1,4}-[0-9]{1,8}$'),        -- serie-número de la guía del remitente
  fecha date NOT NULL,                                                  -- emisión o inicio del traslado
  motivo char(2) NOT NULL CHECK (motivo IN ('01','02','03','04','05','06','07','08','09','13','14','17','18','19')),   -- catálogo 20
  destinatario text CHECK (destinatario ~ '^[0-9A-Z]{8,15}$'),           -- RUC o documento del destinatario
  nombre text CHECK (length(nombre) BETWEEN 2 AND 120),
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  usuario_id uuid NOT NULL DEFAULT app_usuario_id(),
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, guia)
);
CREATE INDEX ctb_guia_fecha ON ctb_guia (empresa_id, fecha);
ALTER TABLE ctb_guia ENABLE ROW LEVEL SECURITY;
ALTER TABLE ctb_guia FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON ctb_guia USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON ctb_guia FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('contabilidad');
CREATE TRIGGER auditar_ctb_guia AFTER INSERT OR UPDATE OR DELETE ON ctb_guia FOR EACH ROW EXECUTE FUNCTION tg_auditar();
COMMENT ON TABLE ctb_guia IS 'capa=modulo;modulo=contabilidad';
GRANT SELECT, INSERT, DELETE ON ctb_guia TO nexia_app;
