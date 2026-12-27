-- ============================================================================================================
-- v1.26 · Migración 0118 · Revisión diaria del chofer y del auto (D-263)
-- La empresa de taxis revisa cada día, en el paradero, si el chofer se presenta en condiciones (uniforme, aseo, documentos) y si el auto
-- está en orden (limpieza, llantas, luces). Antes se marcaba en el mismo cuaderno de la cuota. Una revisión por asociado y día; el chofer y
-- el auto se marcan por separado (en orden u observado) con una observación opcional. Se corrige el mismo día volviendo a marcar.
-- ============================================================================================================
CREATE TABLE cbc_revision (
  empresa_id uuid NOT NULL,
  asociado_id uuid NOT NULL,
  fecha date NOT NULL,
  chofer boolean,                                                             -- true en orden, false observado, null sin revisar
  auto boolean,
  observacion text CHECK (length(observacion) BETWEEN 3 AND 200),
  PRIMARY KEY (empresa_id, asociado_id, fecha),
  FOREIGN KEY (empresa_id, asociado_id) REFERENCES cbc_asociado(empresa_id, id),
  CHECK (chofer IS NOT NULL OR auto IS NOT NULL)
);
CREATE INDEX cbc_revision_fecha ON cbc_revision (empresa_id, fecha);
ALTER TABLE cbc_revision ENABLE ROW LEVEL SECURITY;
ALTER TABLE cbc_revision FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON cbc_revision USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON cbc_revision FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('cobranza_cuotas');
CREATE TRIGGER auditar_cbc_revision AFTER INSERT OR UPDATE OR DELETE ON cbc_revision FOR EACH ROW EXECUTE FUNCTION tg_auditar();
COMMENT ON TABLE cbc_revision IS 'capa=modulo;modulo=cobranza_cuotas';
GRANT SELECT, INSERT, UPDATE ON cbc_revision TO nexia_app;
