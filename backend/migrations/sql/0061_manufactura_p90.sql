-- ============================================================================================================
-- v0.69 · Migración 0061 · Manufactura P-90 respondido por Pablo el 03/12 (D-172)
-- (a) Las segundas entran a su almacén (211103) a costo cero: todo el costo de la OP lo llevan las prendas de primera.
-- (b) Costo minuto: la mano de obra directa del mes (remuneración básica más beneficios sociales) entre los minutos producidos del mes;
--     cada OP carga sus minutos a ese costo en el libro de costos. La indirecta va al CIF, que Costos reparte por minutos (D-119).
-- (c) Ingreso por partes antes de liquidar: la parte entra a la 21 al costo acumulado de la OP en proporción a las prendas programadas;
--     al liquidar entra lo que falta con el costo total menos lo ya ingresado, y así la diferencia va al costo de ventas de lo que sigue.
-- Manufactura no lee tablas de Planillas (D-013): la mano de obra del mes se registra como importe.
-- ============================================================================================================
CREATE TABLE mfg_mano_obra (                                               -- valorización de los minutos de un mes
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  importe numeric(14,2) NOT NULL CHECK (importe > 0),                       -- mano de obra directa del mes: básica más beneficios sociales
  minutos numeric(12,1) NOT NULL CHECK (minutos > 0),                       -- minutos producidos del mes
  costo_minuto numeric(14,6) NOT NULL CHECK (costo_minuto > 0),
  minutos_sin_op numeric(12,1) NOT NULL CHECK (minutos_sin_op >= 0),        -- sin OP o de una OP que ya no está vigente
  sin_op numeric(14,2) NOT NULL CHECK (sin_op >= 0),                        -- lo de esos minutos: no se imputa a ninguna orden
  observacion text CHECK (length(observacion) BETWEEN 2 AND 300),
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, periodo),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)
);
CREATE TABLE mfg_mano_obra_op (                                            -- lo que cada OP cargó al costo minuto del mes
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  op_id uuid NOT NULL,
  minutos numeric(12,1) NOT NULL CHECK (minutos > 0),
  importe numeric(14,2) NOT NULL CHECK (importe >= 0),
  PRIMARY KEY (empresa_id, documento_id, op_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES mfg_mano_obra(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id)
);
CREATE TABLE mfg_ingreso_parcial (                                         -- producto terminado que entra a la 21 antes de liquidar la OP
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  op_id uuid NOT NULL,
  fecha date NOT NULL,
  almacen text NOT NULL CHECK (almacen ~ '^[A-Z0-9_-]{1,20}$'),
  cantidad numeric(14,3) NOT NULL CHECK (cantidad > 0),
  costo numeric(14,2) NOT NULL CHECK (costo > 0),                           -- costo acumulado × cantidad ÷ programada
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id)
);
DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['mfg_mano_obra','mfg_mano_obra_op','mfg_ingreso_parcial'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''manufactura'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=manufactura');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT ON mfg_mano_obra, mfg_mano_obra_op, mfg_ingreso_parcial TO nexia_app;

ALTER TABLE mfg_liquidacion
  ADD COLUMN parcial_cantidad numeric(14,3) NOT NULL DEFAULT 0 CHECK (parcial_cantidad >= 0),   -- lo que ya entró por partes
  ADD COLUMN parcial_costo numeric(14,2) NOT NULL DEFAULT 0 CHECK (parcial_costo >= 0),
  ADD COLUMN segundas_item_id uuid,                                                            -- adonde entran las segundas a costo cero
  ADD COLUMN segundas_almacen text CHECK (segundas_almacen ~ '^[A-Z0-9_-]{1,20}$'),
  ADD CONSTRAINT mfg_liquidacion_segundas_ingreso_check CHECK ((segundas_item_id IS NULL) = (segundas_almacen IS NULL)),
  ADD CONSTRAINT mfg_liquidacion_segundas_item_fkey FOREIGN KEY (empresa_id, segundas_item_id) REFERENCES item(empresa_id, id);
