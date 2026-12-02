-- ============================================================================================================
-- v0.64 · Migración 0056 · NEXIA Manufactura M.6: calidad en todas las etapas (D-166)
-- Cada empresa tiene su tabla de defectos. El inspector revisa prendas en una etapa de la OP y anota cada defecto con su destino: reproceso
-- (sigue en la etapa), segunda o merma. Las segundas y la merma de una inspección salen del proceso de esa etapa con un parte de avance ligado a
-- ella, así el avance y la liquidación las cuentan una sola vez. Las segundas las registra Calidad (D-022).
-- ============================================================================================================
CREATE TABLE mfg_defecto (
  empresa_id uuid NOT NULL,
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9-]{1,10}$'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 80),
  activo boolean NOT NULL DEFAULT true,
  PRIMARY KEY (empresa_id, codigo)
);
CREATE TABLE mfg_inspeccion (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  op_id uuid NOT NULL,
  etapa text NOT NULL,
  fecha date NOT NULL,
  inspector text NOT NULL CHECK (inspector ~ '^[A-Z0-9-]{1,15}$'),         -- código del inspector; su nombre vive en Planillas
  revisadas integer NOT NULL CHECK (revisadas > 0),
  resultado text NOT NULL CHECK (resultado IN ('aprobado','observado','rechazado')),
  observacion text CHECK (length(observacion) BETWEEN 2 AND 200),
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, id),
  FOREIGN KEY (empresa_id, op_id, etapa) REFERENCES mfg_op_etapa(empresa_id, op_id, etapa)
);
CREATE TABLE mfg_inspeccion_defecto (
  empresa_id uuid NOT NULL,
  inspeccion_id uuid NOT NULL,
  defecto text NOT NULL,
  destino text NOT NULL CHECK (destino IN ('reproceso','segunda','merma')),
  cantidad integer NOT NULL CHECK (cantidad > 0),
  PRIMARY KEY (empresa_id, inspeccion_id, defecto, destino),
  FOREIGN KEY (empresa_id, inspeccion_id) REFERENCES mfg_inspeccion(empresa_id, id),
  FOREIGN KEY (empresa_id, defecto) REFERENCES mfg_defecto(empresa_id, codigo)
);
ALTER TABLE mfg_avance ADD COLUMN inspeccion_id uuid,
  ADD FOREIGN KEY (empresa_id, inspeccion_id) REFERENCES mfg_inspeccion(empresa_id, id);
DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['mfg_defecto','mfg_inspeccion','mfg_inspeccion_defecto'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''manufactura'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=manufactura');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON mfg_defecto TO nexia_app;
GRANT SELECT, INSERT ON mfg_inspeccion, mfg_inspeccion_defecto TO nexia_app;
