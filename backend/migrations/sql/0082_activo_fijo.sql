-- ============================================================================================================
-- v0.90 · Migración 0082 · NEXIA Activo fijo AF.1: clases, registro de bienes y depreciación mensual (D-205)
-- Pablo, 11/12: «primero activo fijo y luego drawback»; el activo fijo es la base y de ahí se separa la depreciación por sector
-- (transporte por kilómetro, minería por toneladas u horas, avícola por semanas de postura). Se rescata la estructura de v31
-- (activos_fijos) y de la microapp de LIVES, con las reglas de la v2: cuentas a 6 dígitos, asiento por plantilla desde el evento,
-- depreciación contable y tributaria separadas con su diferencia temporal, y carga inicial con la depreciación acumulada al corte.
-- ============================================================================================================
INSERT INTO modulo (codigo, nombre, capa) VALUES ('activo_fijo', 'Activo fijo', 'modulo');
INSERT INTO edicion_modulo SELECT edicion, 'activo_fijo', bool_or(modulo = 'contabilidad' AND incluido) FROM edicion_modulo GROUP BY edicion;
INSERT INTO permiso VALUES ('activo_fijo.activo.administrar','activo_fijo','Administrar clases de activo y el registro de bienes',false),
                           ('activo_fijo.depreciacion.registrar','activo_fijo','Registrar lecturas de uso y la depreciación del periodo',false);

CREATE TABLE af_clase (                                                     -- clase de activo: cuentas, método y tasas por defecto
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9-]{2,10}$'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 80),
  cuenta_activo text NOT NULL CHECK (cuenta_activo ~ '^[0-9]{6}$'),          -- 33xxxx
  deprecia boolean NOT NULL DEFAULT true,                                     -- los terrenos no se deprecian
  cuenta_acumulada text CHECK (cuenta_acumulada ~ '^[0-9]{6}$'),              -- 39xxxx
  cuenta_gasto text CHECK (cuenta_gasto ~ '^[0-9]{6}$'),                      -- 68xxxx
  metodo text CHECK (metodo IN ('linea_recta','unidades','saldo_decreciente','suma_digitos')),
  vida_util_meses int CHECK (vida_util_meses BETWEEN 1 AND 1200),
  unidad text CHECK (unidad IN ('km','hora','tonelada','unidad','semana')),   -- del método de unidades de producción
  tasa_tributaria numeric(5,2) CHECK (tasa_tributaria > 0 AND tasa_tributaria <= 100),   -- % anual máximo deducible (LIR)
  activa boolean NOT NULL DEFAULT true,
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, codigo),
  CHECK (deprecia = (cuenta_acumulada IS NOT NULL AND cuenta_gasto IS NOT NULL AND metodo IS NOT NULL AND vida_util_meses IS NOT NULL AND tasa_tributaria IS NOT NULL)),
  CHECK ((coalesce(metodo, '') = 'unidades') = (unidad IS NOT NULL))
);

CREATE TABLE af_activo (                                                    -- el bien
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9-]{1,20}$'),
  descripcion text NOT NULL CHECK (length(descripcion) BETWEEN 2 AND 200),
  clase_id uuid NOT NULL,
  marca text CHECK (length(marca) BETWEEN 1 AND 60),
  modelo text CHECK (length(modelo) BETWEEN 1 AND 60),
  serie text CHECK (length(serie) BETWEEN 1 AND 60),
  placa text CHECK (placa ~ '^[A-Z0-9-]{3,10}$'),                             -- unidades de transporte
  ubicacion text CHECK (length(ubicacion) BETWEEN 2 AND 80),                  -- sede o lugar
  centro_costo_id uuid NOT NULL,                                              -- a dónde va su depreciación
  comprobante text CHECK (length(comprobante) BETWEEN 3 AND 40),              -- documento de adquisición
  adquisicion date NOT NULL,
  inicio date NOT NULL,                                                       -- desde cuándo se usa y se deprecia
  costo numeric(18,2) NOT NULL CHECK (costo > 0),                             -- en moneda funcional
  residual numeric(18,2) NOT NULL DEFAULT 0 CHECK (residual >= 0),
  metodo text CHECK (metodo IN ('linea_recta','unidades','saldo_decreciente','suma_digitos')),
  vida_util_meses int CHECK (vida_util_meses BETWEEN 1 AND 1200),
  unidades_vida numeric(14,2) CHECK (unidades_vida > 0),                      -- km, horas o toneladas de toda su vida útil
  tasa_tributaria numeric(5,2) CHECK (tasa_tributaria > 0 AND tasa_tributaria <= 100),
  leasing boolean NOT NULL DEFAULT false,                                     -- arrendamiento financiero: se deprecia en el plazo del contrato
  corte char(7) CHECK (corte ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),                 -- último periodo depreciado antes de NEX.IA (carga inicial)
  acumulada_inicial numeric(18,2) NOT NULL DEFAULT 0 CHECK (acumulada_inicial >= 0),
  tributaria_inicial numeric(18,2) NOT NULL DEFAULT 0 CHECK (tributaria_inicial >= 0),
  unidades_iniciales numeric(14,2) NOT NULL DEFAULT 0 CHECK (unidades_iniciales >= 0),
  estado text NOT NULL DEFAULT 'activo' CHECK (estado IN ('activo','baja','vendido')),
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, codigo),
  FOREIGN KEY (empresa_id, clase_id) REFERENCES af_clase(empresa_id, id),
  FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id),
  CHECK (inicio >= adquisicion),
  CHECK (residual < costo),
  CHECK (acumulada_inicial <= costo - residual AND tributaria_inicial <= costo),
  CHECK (corte IS NOT NULL OR (acumulada_inicial = 0 AND tributaria_inicial = 0 AND unidades_iniciales = 0)),
  CHECK ((metodo IS NULL) = (vida_util_meses IS NULL AND tasa_tributaria IS NULL)),
  CHECK ((coalesce(metodo, '') = 'unidades') = (unidades_vida IS NOT NULL))
);
CREATE UNIQUE INDEX af_activo_placa ON af_activo (empresa_id, placa) WHERE placa IS NOT NULL;

CREATE TABLE af_lectura (                                                   -- uso del periodo para el método de unidades de producción
  empresa_id uuid NOT NULL,
  activo_id uuid NOT NULL,
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  unidades numeric(14,2) NOT NULL CHECK (unidades >= 0),
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, activo_id, periodo),
  FOREIGN KEY (empresa_id, activo_id) REFERENCES af_activo(empresa_id, id)
);

CREATE TABLE af_depreciacion (                                              -- depreciación del periodo (documento DAF)
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  contable numeric(18,2) NOT NULL CHECK (contable >= 0),
  tributaria numeric(18,2) NOT NULL CHECK (tributaria >= 0),
  anulada boolean NOT NULL DEFAULT false,
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)
);
CREATE UNIQUE INDEX af_depreciacion_periodo ON af_depreciacion (empresa_id, periodo) WHERE NOT anulada;

CREATE TABLE af_depreciacion_linea (                                        -- lo de cada bien en el periodo
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  activo_id uuid NOT NULL,
  unidades numeric(14,2) CHECK (unidades >= 0),
  contable numeric(18,2) NOT NULL CHECK (contable >= 0),
  tributaria numeric(18,2) NOT NULL CHECK (tributaria >= 0),
  acumulada numeric(18,2) NOT NULL CHECK (acumulada >= 0),                    -- contable acumulada después del periodo
  tributaria_acumulada numeric(18,2) NOT NULL CHECK (tributaria_acumulada >= 0),
  PRIMARY KEY (empresa_id, documento_id, activo_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES af_depreciacion(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, activo_id) REFERENCES af_activo(empresa_id, id)
);
CREATE INDEX af_depreciacion_linea_activo ON af_depreciacion_linea (empresa_id, activo_id);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['af_clase','af_activo','af_lectura','af_depreciacion','af_depreciacion_linea'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    IF t <> 'af_clase' THEN                                                   -- las clases son configuración de referencia de toda empresa
      EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''activo_fijo'')', t);
    END IF;
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS ''capa=modulo;modulo=activo_fijo''', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON af_clase, af_activo, af_lectura, af_depreciacion TO nexia_app;
GRANT SELECT, INSERT ON af_depreciacion_linea TO nexia_app;
CREATE TRIGGER config_sensible BEFORE INSERT OR UPDATE OR DELETE ON af_clase FOR EACH ROW EXECUTE FUNCTION tg_config_sensible('activo_fijo.activo.administrar');
