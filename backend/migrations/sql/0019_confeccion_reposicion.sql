-- ============================================================================================================
-- v0.27 · Migración 0019 · NEXIA Confección: reposición de piezas (fase 4, bloque 4.3c; D-121)
-- Pablo (28/11): los talleres no suelen recibir las piezas completas y piden reposición al cliente.
-- Solicitud de reposición (documento SRP) por paquete y pieza (delantero, manga, cuello…), por pieza fallada en la
-- recepción o faltante detectada después; la faltante descuenta del paquete en el acto. La llegada de la reposición
-- con la guía del cliente suma al paquete. Prendas útiles = recibidas − falladas − faltantes + repuestas.
-- ============================================================================================================

ALTER TABLE conf_paquete ADD COLUMN faltantes integer NOT NULL DEFAULT 0 CHECK (faltantes >= 0),
  ADD COLUMN repuestas integer NOT NULL DEFAULT 0 CHECK (repuestas >= 0);
ALTER TABLE conf_paquete DROP CONSTRAINT conf_paquete_check;
ALTER TABLE conf_paquete ADD CONSTRAINT conf_paquete_check CHECK (falladas + faltantes <= recibidas AND repuestas <= falladas + faltantes);

CREATE TABLE conf_reposicion (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  fecha date NOT NULL,
  observacion text CHECK (length(observacion) BETWEEN 1 AND 300),
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)
);

CREATE TABLE conf_reposicion_linea (
  empresa_id uuid NOT NULL,
  reposicion_id uuid NOT NULL,
  linea smallint NOT NULL CHECK (linea >= 1),
  paquete_id uuid NOT NULL,
  pieza text NOT NULL CHECK (length(pieza) BETWEEN 1 AND 30),
  motivo text NOT NULL CHECK (motivo IN ('fallada','faltante')),
  solicitada integer NOT NULL CHECK (solicitada > 0),
  recibida integer NOT NULL DEFAULT 0 CHECK (recibida >= 0 AND recibida <= solicitada),
  PRIMARY KEY (empresa_id, reposicion_id, linea),
  FOREIGN KEY (empresa_id, reposicion_id) REFERENCES conf_reposicion(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, paquete_id) REFERENCES conf_paquete(empresa_id, id)
);

CREATE TABLE conf_reposicion_entrega (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  reposicion_id uuid NOT NULL,
  guia text NOT NULL CHECK (guia ~ '^[A-Z0-9]{4}-[0-9]{1,8}$'),
  fecha date NOT NULL,
  UNIQUE (empresa_id, reposicion_id, guia),
  FOREIGN KEY (empresa_id, reposicion_id) REFERENCES conf_reposicion(empresa_id, documento_id)
);

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['conf_reposicion','conf_reposicion_linea','conf_reposicion_entrega'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''confeccion'')', t);
    EXECUTE format('GRANT SELECT, INSERT, UPDATE ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=confeccion');
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
  END LOOP;
END $$;
