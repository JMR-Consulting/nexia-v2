-- ============================================================================================================
-- v1.29 · Migración 0121 · Expediente de fehaciencia de la auditoría preventiva (D-267)
-- Prototipo de la auditoría preventiva (D-261, D-262): por cada proveedor observado en el Registro de Compras analizado, los ocho documentos
-- que hay que reunir antes de que llegue el requerimiento, marcados como archivados. El contribuyente es el RUC de los libros analizados
-- (sale del nombre del TXT del PLE): un estudio audita a varios clientes y un mismo proveedor puede estar en varios.
-- ============================================================================================================
CREATE TABLE ctb_fehaciencia (                                              -- un documento del expediente de un proveedor
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  contribuyente char(11) NOT NULL CHECK (contribuyente ~ '^[0-9]{11}$'),
  ruc char(11) NOT NULL CHECK (ruc ~ '^[0-9]{11}$'),                         -- proveedor observado
  documento text NOT NULL CHECK (documento IN ('comprobante','orden','contrato','guia','almacen','pago','coordinacion','prestacion')),
  archivado boolean NOT NULL,
  proveedor text CHECK (length(proveedor) BETWEEN 1 AND 200),               -- razón social como vino en el registro
  PRIMARY KEY (empresa_id, contribuyente, ruc, documento)
);

ALTER TABLE ctb_fehaciencia ENABLE ROW LEVEL SECURITY;
ALTER TABLE ctb_fehaciencia FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON ctb_fehaciencia USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON ctb_fehaciencia FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('contabilidad');
CREATE TRIGGER auditar_ctb_fehaciencia AFTER INSERT OR UPDATE OR DELETE ON ctb_fehaciencia FOR EACH ROW EXECUTE FUNCTION tg_auditar();
COMMENT ON TABLE ctb_fehaciencia IS 'capa=modulo;modulo=contabilidad';
GRANT SELECT, INSERT, UPDATE ON ctb_fehaciencia TO nexia_app;
GRANT SELECT ON ctb_fehaciencia TO nexia_motor;
