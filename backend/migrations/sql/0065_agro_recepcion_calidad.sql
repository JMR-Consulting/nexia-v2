-- ============================================================================================================
-- v0.73 · Migración 0065 · NEXIA Agroexportación A.1 y A.2: maestros, recepción en balanza y calidad de recepción (D-178)
-- Pablo, 03/12: se empieza por A.1 y A.2; productos como páprika, ajo y pasas; el sector acopia a productores y también alquila terrenos
-- para sembrar y cosechar; al productor se le paga por kilo neto recibido, por calibre y categoría (A.3). Contrato de alcance v0.1.
-- El fundo es propio, alquilado (con su arrendador) o del productor; el lote de campo lleva su cultivo y sus hectáreas, y la campaña,
-- su siembra. El ticket de balanza (documento TBR) registra lo que entra a planta y es el código de trazabilidad del lote de recepción.
-- La calidad de recepción guarda la muestra, los parámetros del producto, los defectos y la distribución por calibre y categoría.
-- ============================================================================================================
INSERT INTO modulo (codigo, nombre, capa) VALUES ('agro', 'Agroexportación', 'modulo');
INSERT INTO edicion_modulo SELECT e.codigo, 'agro', e.codigo = 'enterprise' FROM edicion e;
INSERT INTO permiso VALUES ('agro.maestro.administrar','agro','Administrar fundos, lotes de campo, campañas, fichas de producto y defectos',false),
                           ('agro.recepcion.registrar','agro','Registrar tickets de recepción en balanza',false),
                           ('agro.calidad.registrar','agro','Registrar la calidad de recepción',false);

ALTER TABLE item DROP CONSTRAINT item_tipo_check;
ALTER TABLE item ADD CONSTRAINT item_tipo_check CHECK (tipo IN ('hilo','tela','avio','prenda','servicio','suministro','agricola','otro'));

CREATE TABLE agr_fundo (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9-]{1,12}$'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 80),
  tenencia text NOT NULL CHECK (tenencia IN ('propio','alquilado','productor')),
  tercero_id uuid,                                                           -- arrendador (alquilado) o productor
  ubicacion text CHECK (length(ubicacion) BETWEEN 2 AND 120),
  hectareas numeric(10,2) CHECK (hectareas > 0),
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, codigo),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id),
  CHECK ((tenencia = 'propio') = (tercero_id IS NULL))
);
CREATE TABLE agr_lote_campo (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  fundo_id uuid NOT NULL,
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9-]{1,12}$'),
  item_id uuid NOT NULL,                                                     -- el cultivo (ítem agrícola)
  variedad text CHECK (length(variedad) BETWEEN 1 AND 40),
  hectareas numeric(10,2) NOT NULL CHECK (hectareas > 0),
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, fundo_id, codigo),
  FOREIGN KEY (empresa_id, fundo_id) REFERENCES agr_fundo(empresa_id, id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)
);
CREATE TABLE agr_campana (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  lote_id uuid NOT NULL,
  codigo text NOT NULL CHECK (codigo ~ '^[0-9]{4}(-[A-Z0-9]{1,4})?$'),      -- 2026 o 2026-1
  siembra date NOT NULL,
  cosecha_desde date CHECK (cosecha_desde >= siembra),
  estado text NOT NULL DEFAULT 'abierta' CHECK (estado IN ('abierta','cerrada')),
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, lote_id, codigo),
  FOREIGN KEY (empresa_id, lote_id) REFERENCES agr_lote_campo(empresa_id, id)
);
CREATE UNIQUE INDEX agr_campana_una_abierta ON agr_campana (empresa_id, lote_id) WHERE estado = 'abierta';

CREATE TABLE agr_clasificacion (                                            -- calibres y categorías de cada producto
  empresa_id uuid NOT NULL,
  item_id uuid NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('calibre','categoria')),
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9+-]{1,10}$'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 40),
  orden smallint NOT NULL CHECK (orden BETWEEN 1 AND 99),
  PRIMARY KEY (empresa_id, item_id, tipo, codigo),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)
);
CREATE TABLE agr_parametro (                                                -- parámetros de calidad del producto (humedad, color ASTA, °Brix...)
  empresa_id uuid NOT NULL,
  item_id uuid NOT NULL,
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9_]{1,12}$'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 40),
  unidad text NOT NULL CHECK (length(unidad) BETWEEN 1 AND 12),
  minimo numeric(12,3),
  maximo numeric(12,3),
  PRIMARY KEY (empresa_id, item_id, codigo),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  CHECK (minimo IS NULL OR maximo IS NULL OR minimo <= maximo)
);
CREATE TABLE agr_defecto (
  empresa_id uuid NOT NULL,
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9]{1,10}$'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 60),
  PRIMARY KEY (empresa_id, codigo)
);

CREATE TABLE agr_recepcion (                                                -- ticket de balanza: el lote de recepción
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  fecha date NOT NULL,
  origen text NOT NULL CHECK (origen IN ('acopio','propio')),
  tercero_id uuid,                                                           -- el productor, en el acopio
  fundo_id uuid,
  campana_id uuid,                                                           -- la campaña del lote propio o alquilado
  item_id uuid NOT NULL,
  variedad text CHECK (length(variedad) BETWEEN 1 AND 40),
  guia text CHECK (guia ~ '^[A-Z0-9]{1,4}-[0-9]{1,8}$'),
  placa text CHECK (placa ~ '^[A-Z0-9]{6,7}$'),
  envase text NOT NULL CHECK (length(envase) BETWEEN 2 AND 20),              -- jabas, sacos, cajas
  envases integer NOT NULL CHECK (envases > 0),
  peso_bruto numeric(12,3) NOT NULL CHECK (peso_bruto > 0),
  tara numeric(12,3) NOT NULL DEFAULT 0 CHECK (tara >= 0),
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, tercero_id, guia),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id),
  FOREIGN KEY (empresa_id, fundo_id) REFERENCES agr_fundo(empresa_id, id),
  FOREIGN KEY (empresa_id, campana_id) REFERENCES agr_campana(empresa_id, id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  CHECK (tara < peso_bruto),
  CHECK ((origen = 'acopio') = (tercero_id IS NOT NULL AND guia IS NOT NULL)),
  CHECK ((origen = 'propio') = (campana_id IS NOT NULL))
);
CREATE TABLE agr_calidad (
  empresa_id uuid NOT NULL,
  recepcion_id uuid NOT NULL,
  fecha date NOT NULL,
  muestra numeric(10,3) NOT NULL CHECK (muestra > 0),                      -- kilos de la muestra
  dictamen text NOT NULL CHECK (dictamen IN ('aceptado','aceptado_descuento','rechazado')),
  descuento numeric(5,2) CHECK (descuento > 0 AND descuento < 100),         -- % por calidad acordado con el productor
  observacion text CHECK (length(observacion) BETWEEN 2 AND 200),
  PRIMARY KEY (empresa_id, recepcion_id),
  FOREIGN KEY (empresa_id, recepcion_id) REFERENCES agr_recepcion(empresa_id, documento_id),
  CHECK ((dictamen = 'aceptado_descuento') = (descuento IS NOT NULL))
);
CREATE TABLE agr_calidad_parametro (
  empresa_id uuid NOT NULL,
  recepcion_id uuid NOT NULL,
  codigo text NOT NULL,
  valor numeric(12,3) NOT NULL,
  PRIMARY KEY (empresa_id, recepcion_id, codigo),
  FOREIGN KEY (empresa_id, recepcion_id) REFERENCES agr_calidad(empresa_id, recepcion_id)
);
CREATE TABLE agr_calidad_defecto (
  empresa_id uuid NOT NULL,
  recepcion_id uuid NOT NULL,
  codigo text NOT NULL,
  porcentaje numeric(5,2) NOT NULL CHECK (porcentaje > 0 AND porcentaje <= 100),
  PRIMARY KEY (empresa_id, recepcion_id, codigo),
  FOREIGN KEY (empresa_id, recepcion_id) REFERENCES agr_calidad(empresa_id, recepcion_id),
  FOREIGN KEY (empresa_id, codigo) REFERENCES agr_defecto(empresa_id, codigo)
);
CREATE TABLE agr_calidad_clase (                                            -- distribución del lote por calibre y categoría
  empresa_id uuid NOT NULL,
  recepcion_id uuid NOT NULL,
  calibre text NOT NULL,
  categoria text NOT NULL,
  porcentaje numeric(5,2) NOT NULL CHECK (porcentaje > 0 AND porcentaje <= 100),
  PRIMARY KEY (empresa_id, recepcion_id, calibre, categoria),
  FOREIGN KEY (empresa_id, recepcion_id) REFERENCES agr_calidad(empresa_id, recepcion_id)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['agr_fundo','agr_lote_campo','agr_campana','agr_clasificacion','agr_parametro','agr_defecto','agr_recepcion',
                           'agr_calidad','agr_calidad_parametro','agr_calidad_defecto','agr_calidad_clase'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''agro'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=agro');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON agr_fundo, agr_lote_campo, agr_campana, agr_recepcion, agr_calidad TO nexia_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON agr_defecto TO nexia_app;
GRANT SELECT, INSERT, DELETE ON agr_clasificacion, agr_parametro, agr_calidad_parametro, agr_calidad_defecto, agr_calidad_clase TO nexia_app;
