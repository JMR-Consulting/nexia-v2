-- ============================================================================================================
-- v0.51 · Migración 0043 · Comercial y exportación C.2: producción del pedido en planta propia o en un taller tercero (D-147)
-- El pedido aceptado se asigna por estilo: a planta o a un taller con RUC (CE-2). Comercial lo publica por evento; Confección lo
-- recibe como requerimiento y lo convierte en su orden (con el servicio del taller si va a tercero); de vuelta, Confección informa
-- por evento la orden abierta y las prendas despachadas. Ningún módulo lee las tablas del otro (D-013).
-- ============================================================================================================
CREATE TABLE com_pedido_produccion (
  empresa_id uuid NOT NULL,
  pedido_id uuid NOT NULL,
  estilo text NOT NULL CHECK (length(estilo) BETWEEN 1 AND 40),
  destino text NOT NULL CHECK (destino IN ('planta','tercero')),
  tercero_id uuid,                                                       -- el taller, si va a tercero
  servicio text CHECK (length(servicio) BETWEEN 3 AND 80),
  precio numeric(12,4) CHECK (precio > 0),                                -- soles por prenda pactados con el taller
  entrega date NOT NULL,                                                  -- fecha comprometida de producción
  solicitado date NOT NULL,
  prendas integer NOT NULL CHECK (prendas > 0),
  orden text CHECK (length(orden) BETWEEN 3 AND 30),                     -- registro de la orden de Confección, informado por evento
  despachadas integer NOT NULL DEFAULT 0 CHECK (despachadas >= 0),
  estado text NOT NULL DEFAULT 'solicitada' CHECK (estado IN ('solicitada','en_proceso','despachada')),
  PRIMARY KEY (empresa_id, pedido_id, estilo),
  FOREIGN KEY (empresa_id, pedido_id) REFERENCES com_pedido(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id),
  CHECK ((destino = 'tercero') = (tercero_id IS NOT NULL AND servicio IS NOT NULL AND precio IS NOT NULL)),
  CHECK (destino = 'tercero' OR (servicio IS NULL AND precio IS NULL))
);
CREATE TABLE conf_requerimiento (                                         -- lo que Comercial pide producir, hasta volverse orden
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  evento_id uuid NOT NULL,
  pedido_id uuid NOT NULL,                                                -- documento del pedido (plataforma)
  pedido text NOT NULL,
  po text NOT NULL,
  cliente_id uuid NOT NULL,
  estilo text NOT NULL,
  descripcion text NOT NULL,
  destino text NOT NULL CHECK (destino IN ('planta','tercero')),
  tercero_id uuid,
  servicio text,
  precio_servicio numeric(12,4),
  entrega date NOT NULL,
  lineas jsonb NOT NULL,                                                  -- [{color, talla, cantidad}]
  estado text NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente','atendido')),
  orden_id uuid,
  recibido timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, evento_id),
  UNIQUE (empresa_id, pedido_id, estilo),
  FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id),
  CHECK ((estado = 'atendido') = (orden_id IS NOT NULL))
);
DO $$ DECLARE t text; m text; BEGIN
  FOREACH t IN ARRAY ARRAY['com_pedido_produccion','conf_requerimiento'] LOOP
    m := CASE WHEN t LIKE 'com_%' THEN 'comercial' ELSE 'confeccion' END;
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(%L)', t, m);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=' || m);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON com_pedido_produccion, conf_requerimiento TO nexia_app;
