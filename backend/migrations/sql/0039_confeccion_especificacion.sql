-- ============================================================================================================
-- v0.47 · Migración 0039 · NEXIA Confección, bloque 4.3b: OC del cliente y hoja de especificaciones (Pablo, 29/11; D-143)
-- Por orden de servicio: número y fecha de la orden de compra del cliente, puntos de medida por talla con su tolerancia, indicaciones
-- de costura y de empaque, y los archivos del cliente (PDF o imagen, hasta 5 MB cada uno, con su huella SHA-256). Los campos son
-- genéricos; la muestra real del taller piloto (P-66) solo ajusta los puntos de medida y las indicaciones que se usan.
-- ============================================================================================================
CREATE TABLE conf_especificacion (
  empresa_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  oc_numero text CHECK (length(oc_numero) BETWEEN 1 AND 40),
  oc_fecha date,
  costura text CHECK (length(costura) <= 2000),
  empaque text CHECK (length(empaque) <= 2000),
  PRIMARY KEY (empresa_id, orden_id),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)
);
CREATE TABLE conf_especificacion_medida (
  empresa_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  posicion integer NOT NULL CHECK (posicion BETWEEN 1 AND 60),
  punto text NOT NULL CHECK (length(punto) BETWEEN 1 AND 60),        -- largo total, ancho de pecho, largo de manga...
  talla text NOT NULL,
  medida numeric(8,2) NOT NULL CHECK (medida > 0),                  -- centímetros
  tolerancia numeric(6,2) NOT NULL CHECK (tolerancia >= 0),         -- ± centímetros
  PRIMARY KEY (empresa_id, orden_id, posicion, talla),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_especificacion(empresa_id, orden_id) ON DELETE CASCADE
);
CREATE TABLE conf_orden_archivo (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  orden_id uuid NOT NULL,
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 120),
  mime text NOT NULL CHECK (mime IN ('application/pdf','image/jpeg','image/png')),
  contenido bytea NOT NULL CHECK (length(contenido) BETWEEN 1 AND 5242880),
  sha256 char(64) NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
  subido_en timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, orden_id, sha256),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)
);
DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['conf_especificacion','conf_especificacion_medida','conf_orden_archivo'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''confeccion'')', t);
    IF t <> 'conf_orden_archivo' THEN   -- el contenido no se copia a la auditoría: el archivo guarda su huella SHA-256 y la hora de subida
      EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    END IF;
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=confeccion');
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE, DELETE ON conf_especificacion, conf_especificacion_medida TO nexia_app;
GRANT SELECT, INSERT, DELETE ON conf_orden_archivo TO nexia_app;
