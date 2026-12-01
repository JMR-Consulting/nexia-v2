-- ============================================================================================================
-- v0.59 · Migración 0051 · NEXIA Manufactura M.2 (primera parte): el núcleo por OP para todos los sectores (D-149, D-161)
-- La OP lleva el producto, la cantidad, las fechas y, si lo hay, el pedido del cliente; su ruta de etapas (configuración de cada empresa:
-- prendas = corte, costura, acabado, calidad; alimentos = recepción, selección, proceso, envasado), cada una en planta o con un tercero; la
-- receta de materiales; y el avance por etapa: lo que entra, lo que sale bueno, la merma y la segunda. La OP es objeto de costo (tipo op).
-- El ingreso a producto terminado y la liquidación de la OP quedan para M.2b (P-02, P-03).
-- ============================================================================================================
INSERT INTO permiso VALUES ('manufactura.op.registrar','manufactura','Registrar órdenes de producción, su ruta, su receta y su avance por etapa',false);

CREATE TABLE mfg_etapa (                                                     -- etapas de producción de la empresa, en su orden habitual
  empresa_id uuid NOT NULL,
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9_]{2,15}$'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 40),
  orden integer NOT NULL CHECK (orden BETWEEN 1 AND 200),                  -- 1 a 50; el resto solo de paso al reordenar
  PRIMARY KEY (empresa_id, codigo),
  UNIQUE (empresa_id, orden)
);
CREATE TABLE mfg_op (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  item_id uuid NOT NULL,                                                     -- el producto que se fabrica
  cantidad numeric(14,3) NOT NULL CHECK (cantidad > 0),                      -- en la unidad base del producto
  fecha date NOT NULL,
  entrega date NOT NULL,
  pedido text CHECK (length(pedido) BETWEEN 1 AND 40),                       -- pedido u orden del cliente, si la OP nace de uno
  estado text NOT NULL DEFAULT 'abierta' CHECK (estado IN ('abierta','en_proceso','terminada','liquidada','anulada')),
  objeto_costo_id uuid NOT NULL,
  motivo_anulacion text CHECK (length(motivo_anulacion) BETWEEN 3 AND 300),
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id),
  CHECK (entrega >= fecha),
  CHECK ((estado = 'anulada') = (motivo_anulacion IS NOT NULL))
);
CREATE TABLE mfg_op_etapa (                                                  -- la ruta de la OP
  empresa_id uuid NOT NULL,
  op_id uuid NOT NULL,
  orden integer NOT NULL CHECK (orden BETWEEN 1 AND 20),
  etapa text NOT NULL,
  destino text NOT NULL CHECK (destino IN ('planta','tercero')),
  tercero_id uuid,
  PRIMARY KEY (empresa_id, op_id, orden),
  UNIQUE (empresa_id, op_id, etapa),
  FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, etapa) REFERENCES mfg_etapa(empresa_id, codigo),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id),
  CHECK ((destino = 'tercero') = (tercero_id IS NOT NULL))
);
CREATE TABLE mfg_op_material (                                               -- la receta: lo que la OP requiere en total
  empresa_id uuid NOT NULL,
  op_id uuid NOT NULL,
  linea integer NOT NULL CHECK (linea BETWEEN 1 AND 100),
  item_id uuid NOT NULL,
  cantidad numeric(14,4) NOT NULL CHECK (cantidad > 0),
  PRIMARY KEY (empresa_id, op_id, linea),
  UNIQUE (empresa_id, op_id, item_id),
  FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)
);
CREATE TABLE mfg_avance (                                                    -- parte de avance de una etapa de la OP
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  op_id uuid NOT NULL,
  etapa text NOT NULL,
  fecha date NOT NULL,
  entra numeric(14,3) NOT NULL DEFAULT 0 CHECK (entra >= 0),
  sale numeric(14,3) NOT NULL DEFAULT 0 CHECK (sale >= 0),                   -- buenas, que pasan a la etapa siguiente
  merma numeric(14,3) NOT NULL DEFAULT 0 CHECK (merma >= 0),
  segunda numeric(14,3) NOT NULL DEFAULT 0 CHECK (segunda >= 0),
  guia text CHECK (guia ~ '^[A-Z0-9]{1,4}-[0-9]{1,8}$'),
  observacion text CHECK (length(observacion) BETWEEN 2 AND 200),
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, id),
  FOREIGN KEY (empresa_id, op_id, etapa) REFERENCES mfg_op_etapa(empresa_id, op_id, etapa),
  CHECK (entra + sale + merma + segunda > 0)
);
DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['mfg_etapa','mfg_op','mfg_op_etapa','mfg_op_material','mfg_avance'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''manufactura'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=manufactura');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE, DELETE ON mfg_etapa TO nexia_app;
GRANT SELECT, INSERT, UPDATE ON mfg_op TO nexia_app;
GRANT SELECT, INSERT ON mfg_op_etapa, mfg_op_material, mfg_avance TO nexia_app;
