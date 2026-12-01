-- ============================================================================================================
-- v0.61 · Migración 0053 · NEXIA Manufactura M.2b: minutos por colaborador y liquidación de la OP (D-163)
-- Parte diario de minutos producidos por colaborador (P-03): fecha, etapa, línea o módulo, código del colaborador (sin su nombre), tipo de
-- trabajador y, si se conoce, la OP. Liquidación de la OP (P-02): Costos cierra su objeto de costo y devuelve el costo real por componente;
-- la prenda buena entra al kárdex como producto terminado (21) a ese costo y sale al costo de ventas al embarcarse (Pablo, 01/12).
-- ============================================================================================================
CREATE TABLE mfg_minutos (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  fecha date NOT NULL,
  etapa text NOT NULL,
  linea text CHECK (linea ~ '^[A-Z0-9 -]{1,15}$'),                          -- línea o módulo
  trabajador text NOT NULL CHECK (trabajador ~ '^[A-Z0-9-]{1,15}$'),        -- código del colaborador; su nombre vive en Planillas
  tipo text CHECK (length(tipo) BETWEEN 2 AND 20),                          -- tipo de trabajador según la empresa
  op_id uuid,
  minutos numeric(6,1) NOT NULL CHECK (minutos > 0 AND minutos <= 1440),
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, id),
  FOREIGN KEY (empresa_id, etapa) REFERENCES mfg_etapa(empresa_id, codigo),
  FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id)
);
CREATE TABLE mfg_liquidacion (
  empresa_id uuid NOT NULL,
  op_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  fecha date NOT NULL,
  buenas numeric(14,3) NOT NULL CHECK (buenas > 0),                          -- salen buenas de la última etapa
  segundas numeric(14,3) NOT NULL CHECK (segundas >= 0),
  merma numeric(14,3) NOT NULL CHECK (merma >= 0),
  minutos numeric(12,1) NOT NULL CHECK (minutos >= 0),
  almacen text,                                                              -- adonde entra el producto terminado; sin él, no entra al kárdex
  material numeric(14,2) NOT NULL, mano_obra numeric(14,2) NOT NULL, servicio numeric(14,2) NOT NULL,
  cif_variable numeric(14,2) NOT NULL, cif_fijo numeric(14,2) NOT NULL,
  observacion text CHECK (length(observacion) BETWEEN 2 AND 300),
  PRIMARY KEY (empresa_id, op_id),
  UNIQUE (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)
);
DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['mfg_minutos','mfg_liquidacion'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''manufactura'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=manufactura');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT ON mfg_minutos, mfg_liquidacion TO nexia_app;
