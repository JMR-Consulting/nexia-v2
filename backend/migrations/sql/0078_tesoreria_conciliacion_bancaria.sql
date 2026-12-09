-- ============================================================================================================
-- v0.86 · Migración 0078 · Tesorería: conciliación bancaria (D-196)
-- El extracto del banco se carga por cuenta y periodo con sus saldos inicial y final (deben cuadrar con sus líneas). Cada línea
-- (abono positivo, cargo negativo) se concilia con un cobro o pago de Tesorería de la misma cuenta y el mismo importe con signo:
-- automáticamente por número de operación o por importe y fecha cercana, o a mano. Un movimiento se concilia una sola vez.
-- Quedan a la vista las partidas en tránsito (movimientos de la empresa que el banco aún no registra) y las del banco sin registrar
-- en la empresa (comisiones, ITF, intereses, depósitos no identificados).
-- ============================================================================================================
CREATE TABLE tes_extracto (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  cuenta_id uuid NOT NULL,
  desde date NOT NULL,
  hasta date NOT NULL,
  saldo_inicial numeric(14,2) NOT NULL,
  saldo_final numeric(14,2) NOT NULL,
  archivo text NOT NULL CHECK (length(archivo) BETWEEN 1 AND 200),
  cargado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  cargado_por uuid NOT NULL REFERENCES usuario(id),
  CHECK (hasta >= desde AND hasta - desde <= 92),
  PRIMARY KEY (empresa_id, id),
  FOREIGN KEY (empresa_id, cuenta_id) REFERENCES tes_cuenta(empresa_id, id),
  EXCLUDE USING gist (empresa_id WITH =, cuenta_id WITH =, daterange(desde, hasta, '[]') WITH &&)   -- sin extractos superpuestos
);
CREATE TABLE tes_extracto_linea (
  empresa_id uuid NOT NULL,
  extracto_id uuid NOT NULL,
  linea integer NOT NULL CHECK (linea BETWEEN 1 AND 5000),
  fecha date NOT NULL,
  descripcion text NOT NULL CHECK (length(descripcion) BETWEEN 1 AND 200),
  operacion text CHECK (length(operacion) BETWEEN 1 AND 40),
  importe numeric(14,2) NOT NULL CHECK (importe <> 0),                       -- abono positivo, cargo negativo
  movimiento_id uuid,                                                        -- cobro o pago de Tesorería con que se concilia
  forma text CHECK (forma IN ('automatica','manual')),
  conciliado_en timestamptz,
  CHECK ((movimiento_id IS NULL) = (forma IS NULL) AND (movimiento_id IS NULL) = (conciliado_en IS NULL)),
  PRIMARY KEY (empresa_id, extracto_id, linea),
  UNIQUE (empresa_id, movimiento_id),
  FOREIGN KEY (empresa_id, extracto_id) REFERENCES tes_extracto(empresa_id, id) ON DELETE CASCADE,
  FOREIGN KEY (empresa_id, movimiento_id) REFERENCES tes_movimiento(empresa_id, documento_id)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['tes_extracto','tes_extracto_linea'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''tesoreria'')', t);
    EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=tesoreria');
  END LOOP;
END $$;
CREATE TRIGGER auditar_tes_extracto AFTER INSERT OR UPDATE OR DELETE ON tes_extracto FOR EACH ROW EXECUTE FUNCTION tg_auditar();
