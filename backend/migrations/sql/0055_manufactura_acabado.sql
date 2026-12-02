-- ============================================================================================================
-- v0.63 · Migración 0055 · NEXIA Manufactura M.5: acabado y empaque (D-165)
-- Planchado, etiquetado y embolsado son etapas de la ruta de la OP con su avance. Acabado agrega lo suyo: la distribución de la OP por color y
-- talla, el empaque por rangos de cajas iguales (el mismo formato del packing list de Comercial) y los saldos de primera, que son excedente de
-- primera calidad que no se embarca y los registra Acabados (D-022). Lo empacado más los saldos no pasa de lo programado por talla ni de lo
-- terminado bueno en la última etapa.
-- ============================================================================================================
CREATE TABLE mfg_op_talla (
  empresa_id uuid NOT NULL,
  op_id uuid NOT NULL,
  color text NOT NULL CHECK (length(color) BETWEEN 1 AND 40),
  talla text NOT NULL CHECK (length(talla) BETWEEN 1 AND 10),
  cantidad integer NOT NULL CHECK (cantidad > 0),
  PRIMARY KEY (empresa_id, op_id, color, talla),
  FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id)
);
CREATE TABLE mfg_caja (                                                     -- rango de cajas iguales
  empresa_id uuid NOT NULL,
  op_id uuid NOT NULL,
  desde integer NOT NULL CHECK (desde >= 1),
  hasta integer NOT NULL CHECK (hasta BETWEEN desde AND 99999),
  fecha date NOT NULL,
  color text NOT NULL,
  talla text NOT NULL,
  prendas_caja integer NOT NULL CHECK (prendas_caja BETWEEN 1 AND 10000),
  peso_neto numeric(9,3) NOT NULL CHECK (peso_neto > 0),                   -- kg por caja
  peso_bruto numeric(9,3) NOT NULL CHECK (peso_bruto > 0),
  largo numeric(6,1) NOT NULL CHECK (largo > 0),                           -- cm
  ancho numeric(6,1) NOT NULL CHECK (ancho > 0),
  alto numeric(6,1) NOT NULL CHECK (alto > 0),
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, op_id, desde),
  FOREIGN KEY (empresa_id, op_id, color, talla) REFERENCES mfg_op_talla(empresa_id, op_id, color, talla),
  CHECK (peso_bruto >= peso_neto)
);
CREATE TABLE mfg_saldo (                                                    -- saldos de primera (D-022)
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  op_id uuid NOT NULL,
  fecha date NOT NULL,
  color text NOT NULL,
  talla text NOT NULL,
  cantidad integer NOT NULL CHECK (cantidad > 0),
  motivo text CHECK (length(motivo) BETWEEN 3 AND 200),
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, id),
  FOREIGN KEY (empresa_id, op_id, color, talla) REFERENCES mfg_op_talla(empresa_id, op_id, color, talla)
);
DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['mfg_op_talla','mfg_caja','mfg_saldo'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''manufactura'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=manufactura');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, DELETE ON mfg_op_talla TO nexia_app;
GRANT SELECT, INSERT ON mfg_caja, mfg_saldo TO nexia_app;
