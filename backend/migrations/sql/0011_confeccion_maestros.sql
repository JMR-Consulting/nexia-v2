-- ============================================================================================================
-- v0.19 · Migración 0011 · NEXIA Confección: maestros del taller (fase 4, bloque 4.1; D-113)
-- Catálogo de operaciones con máquina, minutos estándar y tarifa de destajo; modelos con su ruta de operaciones (minutos
-- y tarifa propios del modelo) y sus tallas; líneas o módulos de costura; operarios con su forma de pago (destajo o
-- jornal, C-2). Tablas del módulo confeccion: solo con el módulo activo (D-013), permiso confeccion.maestro.administrar.
-- ============================================================================================================

CREATE TABLE conf_operacion (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9_-]{1,20}$'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 120),
  maquina text NOT NULL CHECK (maquina IN ('recta','remalladora','recubridora','atracadora','ojaladora','botonera','collaretera','manual','plancha','otra')),
  minutos numeric(8,3) NOT NULL CHECK (minutos > 0),          -- minutos estándar por prenda (referencia del catálogo)
  tarifa numeric(10,4) NOT NULL CHECK (tarifa >= 0),          -- soles por prenda pagados a destajo (referencia)
  activa boolean NOT NULL DEFAULT true,
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

CREATE TABLE conf_modelo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9_-]{1,30}$'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 150),
  cliente_id uuid,                                            -- cliente dueño del modelo (servicio por encargo); NULL: propio
  tallas text[] NOT NULL CHECK (cardinality(tallas) BETWEEN 1 AND 20),
  activo boolean NOT NULL DEFAULT true,
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)
);

-- Ruta del modelo: operaciones en orden, con los minutos y la tarifa que valen para este modelo
CREATE TABLE conf_modelo_operacion (
  empresa_id uuid NOT NULL,
  modelo_id uuid NOT NULL,
  secuencia smallint NOT NULL CHECK (secuencia BETWEEN 1 AND 200),
  operacion_id uuid NOT NULL,
  minutos numeric(8,3) NOT NULL CHECK (minutos > 0),
  tarifa numeric(10,4) NOT NULL CHECK (tarifa >= 0),
  PRIMARY KEY (empresa_id, modelo_id, secuencia),
  UNIQUE (empresa_id, modelo_id, operacion_id),
  FOREIGN KEY (empresa_id, modelo_id) REFERENCES conf_modelo(empresa_id, id) ON DELETE CASCADE,
  FOREIGN KEY (empresa_id, operacion_id) REFERENCES conf_operacion(empresa_id, id)
);

CREATE TABLE conf_linea (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9_-]{1,20}$'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 80),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

CREATE TABLE conf_operario (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9_-]{1,20}$'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 150),
  dni text CHECK (dni ~ '^[0-9]{8}$'),
  pago text NOT NULL CHECK (pago IN ('destajo','jornal')),
  jornal numeric(10,2) CHECK (jornal > 0),                    -- soles por día, solo para jornal
  linea_id uuid,
  activo boolean NOT NULL DEFAULT true,
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, linea_id) REFERENCES conf_linea(empresa_id, id),
  CHECK ((pago = 'jornal') = (jornal IS NOT NULL))
);
CREATE UNIQUE INDEX conf_operario_dni_uq ON conf_operario (empresa_id, dni) WHERE dni IS NOT NULL;

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['conf_operacion','conf_modelo','conf_modelo_operacion','conf_linea','conf_operario'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''confeccion'')', t);
    EXECUTE format('CREATE TRIGGER config_sensible BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_config_sensible(''confeccion.maestro.administrar'')', t);
    EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=confeccion');
  END LOOP;
END $$;
CREATE TRIGGER auditar_conf_operacion AFTER INSERT OR UPDATE OR DELETE ON conf_operacion FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_conf_modelo_operacion AFTER INSERT OR UPDATE OR DELETE ON conf_modelo_operacion FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_conf_operario AFTER INSERT OR UPDATE OR DELETE ON conf_operario FOR EACH ROW EXECUTE FUNCTION tg_auditar();

INSERT INTO permiso VALUES ('confeccion.maestro.administrar','confeccion','Administrar operaciones, modelos, líneas y operarios del taller',false);
