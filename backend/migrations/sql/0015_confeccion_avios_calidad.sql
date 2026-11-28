-- ============================================================================================================
-- v0.23 · Migración 0015 · NEXIA Confección: liquidación y devolución de avíos, calidad interna (fase 4, bloque 4.5; D-117)
-- Liquidación de cada avío de la orden: recibido − consumo estándar (prendas útiles recibidas × consumo) − merma permitida
-- = saldo a devolver, contra lo devuelto al cliente con la guía del taller (documento DAV). Material ajeno: sin valor.
-- Calidad interna: defectos por cupón (paquete y tramo), atribuidos al que cobró ese cupón, con tipo y acción.
-- ============================================================================================================

CREATE TABLE conf_devolucion (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  guia text NOT NULL CHECK (guia ~ '^[A-Z0-9]{4}-[0-9]{1,8}$'),        -- guía de remisión del taller: serie-número
  fecha date NOT NULL,
  observacion text CHECK (length(observacion) BETWEEN 1 AND 300),
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, orden_id, guia),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)
);

CREATE TABLE conf_devolucion_avio (
  empresa_id uuid NOT NULL,
  devolucion_id uuid NOT NULL,
  item_id uuid NOT NULL,
  cantidad numeric(14,4) NOT NULL CHECK (cantidad > 0),
  PRIMARY KEY (empresa_id, devolucion_id, item_id),
  FOREIGN KEY (empresa_id, devolucion_id) REFERENCES conf_devolucion(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)
);

CREATE TABLE conf_defecto (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  paquete_id uuid NOT NULL,
  tramo smallint NOT NULL,
  operario_id uuid,
  linea_id uuid,
  cantidad integer NOT NULL CHECK (cantidad > 0),
  defecto text NOT NULL CHECK (defecto IN ('costura_salida','puntada_saltada','fruncido','medida','mancha','rotura','pieza_cambiada','otro')),
  accion text NOT NULL CHECK (accion IN ('reproceso','segunda')),
  fecha date NOT NULL,
  observacion text CHECK (length(observacion) BETWEEN 1 AND 200),
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  CHECK ((operario_id IS NULL) <> (linea_id IS NULL)),
  FOREIGN KEY (empresa_id, paquete_id) REFERENCES conf_paquete(empresa_id, id),
  FOREIGN KEY (empresa_id, orden_id, tramo) REFERENCES conf_tramo(empresa_id, orden_id, numero),
  FOREIGN KEY (empresa_id, operario_id) REFERENCES conf_operario(empresa_id, id),
  FOREIGN KEY (empresa_id, linea_id) REFERENCES conf_linea(empresa_id, id)
);
CREATE INDEX conf_defecto_fecha ON conf_defecto (empresa_id, fecha);

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['conf_devolucion','conf_devolucion_avio','conf_defecto'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''confeccion'')', t);
    EXECUTE format('GRANT SELECT, INSERT, UPDATE ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=confeccion');
  END LOOP;
END $$;
CREATE TRIGGER auditar_conf_devolucion AFTER INSERT OR UPDATE ON conf_devolucion FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_conf_defecto AFTER INSERT OR UPDATE ON conf_defecto FOR EACH ROW EXECUTE FUNCTION tg_auditar();
